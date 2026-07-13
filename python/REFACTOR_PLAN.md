# Python(`assemble.py`) 리팩토링 계획

## Context (배경)

`python/assemble.py`는 "자동차 조립" 콘솔 마법사의 Python 구현으로, 아래 4가지 문제가 지적되었습니다.

1. **절차지향식 코드로 유지보수가 어려운 구조** — 모든 로직이 모듈 레벨 함수와 `if/elif` 체인으로 구현되어 있고,
   상태(현재 단계, 선택된 부품)가 `q0`~`q4`라는 5개의 전역 변수(`global` 키워드로 수정)로 관리됨.
2. **안전하지 않은 문법 사용** — `except:` (bare except)로 모든 예외를 무차별적으로 삼킴, 전역 가변 상태
   (`global q0` 등), 매직 넘버(1~4)로 부품을 식별.
3. **확장성이 고려되지 않음** — 호환성 규칙이 `is_valid_check()`와 `test_produced_car()` 두 곳에 동일한 조건이
   중복 하드코딩되어 있음. 새 차량 타입/부품을 추가하려면 상수 정의, 메뉴 출력, 범위 검증, `select_*` 함수,
   두 곳의 호환성 검사, 이름 매핑을 모두 손으로 고쳐야 함 (OCP 위반).
4. **유닛 테스트가 없음** — 콘솔 입출력(`input()`, `time.sleep()`)이 로직과 뒤섞여 있어 테스트 하네스를 만들 수
   없음. `python/` 디렉터리에는 테스트 파일이 전혀 없음.

기존에 정리된 요구사항(저장소 루트의 `CLAUDE.md` 참고)은 그대로 유지되어야 합니다:
- 기능은 3단계로 구성: ① 차량 타입 선택 → ② 부품 선택(엔진/제동장치/조향장치) → ③ 완성 차량 테스트(호환성 검사)
- 제한조건 1: Bosch 제동장치 사용 시 조향장치도 반드시 Bosch
- 제한조건 2: Continental(Sedan 미지원), Toyota(SUV 엔진 미지원), WIA(Truck 엔진 미지원), Mando(Truck 제동장치 미지원)

이번 리팩토링의 목표는 **동일한 사용자 시나리오(메뉴 문구, 에러 메시지, RUN/Test 출력)를 유지하면서** 위 4가지 문제를
해소하는 것입니다. Java `v2/`에서 이미 적용된 "I/O를 훅으로 분리해 테스트 가능하게 만드는" 패턴을 Python에도 동일하게
적용합니다.

## 목표 아키텍처

### 1) 도메인 모델을 값 객체로 분리 (전역 변수 제거, 매직 넘버 제거)

`Enum` 기반 타입을 도입하여 정수 매직 넘버를 대체하고, 상태를 전역 변수 대신 하나의 상태 객체(dataclass)에 담습니다.

```python
class CarType(Enum):
    SEDAN = 1
    SUV = 2
    TRUCK = 3

class Engine(Enum):
    GM = 1
    TOYOTA = 2
    WIA = 3
    BROKEN = 4

class BrakeSystem(Enum):
    MANDO = 1
    CONTINENTAL = 2
    BOSCH = 3

class SteeringSystem(Enum):
    BOSCH = 1
    MOBIS = 2

@dataclass
class CarSelection:
    car_type: CarType | None = None
    engine: Engine | None = None
    brake: BrakeSystem | None = None
    steering: SteeringSystem | None = None
```

이렇게 하면 `q0`~`q4` 전역 변수와 `global` 키워드가 사라지고, 상태는 `CarSelection` 인스턴스 하나로 명확해집니다.

### 2) 호환성 규칙을 데이터 테이블로 통합 (중복 제거, 확장성 확보)

현재 `is_valid_check()`와 `test_produced_car()`에 동일한 5개 조건이 두 번 하드코딩되어 있습니다. 이를 하나의
규칙 리스트로 통합하고, RUN과 Test 양쪽에서 동일한 규칙을 재사용합니다. 규칙에는 실패 사유(한국어 메시지)도 함께
보관하여, 새 제약조건을 추가할 때 **리스트에 항목 하나만 추가하면 되도록** 만듭니다.

```python
@dataclass(frozen=True)
class CompatibilityRule:
    is_violated: Callable[[CarSelection], bool]
    reason: str

RULES: list[CompatibilityRule] = [
    CompatibilityRule(
        lambda s: s.car_type == CarType.SEDAN and s.brake == BrakeSystem.CONTINENTAL,
        "Sedan에는 Continental제동장치 사용 불가",
    ),
    CompatibilityRule(
        lambda s: s.car_type == CarType.SUV and s.engine == Engine.TOYOTA,
        "SUV에는 TOYOTA엔진 사용 불가",
    ),
    CompatibilityRule(
        lambda s: s.car_type == CarType.TRUCK and s.engine == Engine.WIA,
        "Truck에는 WIA엔진 사용 불가",
    ),
    CompatibilityRule(
        lambda s: s.car_type == CarType.TRUCK and s.brake == BrakeSystem.MANDO,
        "Truck에는 Mando제동장치 사용 불가",
    ),
    CompatibilityRule(
        lambda s: s.brake == BrakeSystem.BOSCH and s.steering != SteeringSystem.BOSCH,
        "Bosch제동장치에는 Bosch조향장치 이외 사용 불가",
    ),
]

def find_violation(selection: CarSelection) -> CompatibilityRule | None:
    return next((r for r in RULES if r.is_violated(selection)), None)
```

`is_valid_check()`(RUN에서 사용)와 `test_produced_car()`(Test에서 사용)는 모두 `find_violation()` 하나만 호출하도록
바뀌어, 규칙 정의가 한 곳(`RULES`)에만 존재하게 됩니다.

### 3) 절차지향 흐름을 3단계 책임으로 분리

현재 `main()`의 `while True` 루프 하나가 5개 스텝(`step` 정수)을 모두 처리합니다. 이를 요구사항의 3단계
(차량 타입 선택 → 부품 선택 → 테스트)에 맞춰 별도 클래스로 분리하고, 각 클래스는 "이 단계에서 무엇을 보여주고,
무엇을 검증하고, 다음에 무엇을 할지"만 책임지도록 합니다. 엔진/제동장치/조향장치는 "부품 선택" 단계 내부의
하위 스텝으로 유지하되(요구사항상 하나의 개념적 단계), 클래스 내부에서 리스트로 순회하는 구조로 정리해 새
부품 슬롯 추가 시 리스트에 항목만 추가하면 되도록 합니다.

```python
class Wizard:
    def __init__(self, io: "AssembleIO"):
        self.io = io
        self.selection = CarSelection()

    def run(self) -> None: ...          # 전체 루프(3단계 오케스트레이션)
    def _select_car_type(self) -> None: ...
    def _select_parts(self) -> None: ...   # engine -> brake -> steering 순회
    def _test_or_run(self) -> None: ...
```

(정확한 클래스/메서드 이름은 구현 시 기존 함수명과 자연스럽게 매핑되도록 조정 가능하나, 책임 분리 원칙은 유지)

### 4) I/O를 인터페이스로 분리해 테스트 가능하게 만들기 (v2와 동일한 패턴)

Java `v2/Assemble.java`(추상 클래스) + `AssembleConsole`/`AssembleTestable`(구체 서브클래스) 패턴을 Python에
그대로 적용합니다.

```python
class AssembleIO(Protocol):
    def print(self, msg: str) -> None: ...
    def println(self, msg: str) -> None: ...
    def read_line(self) -> str | None: ...
    def clear(self) -> None: ...
    def delay(self, ms: int) -> None: ...

class ConsoleIO:
    """실제 input()/print()/time.sleep() 사용 — 대화형 실행용"""

class TestableIO:
    """미리 준비된 입력 리스트를 순서대로 반환, 출력은 문자열 버퍼에 누적 — pytest에서 사용"""
```

`Wizard`는 생성자로 `AssembleIO`를 주입받아 `input()`/`print()`/`time.sleep()`을 직접 호출하지 않습니다. 이 구조
덕분에 `bare except:`도 제거할 수 있습니다 (숫자 파싱 실패는 `ValueError`만 명시적으로 잡음).

### 5) 유닛 테스트 추가

`pytest` 기반으로 `python/test_assemble.py` (또는 `python/tests/`)를 신설하고, `v2/UnitTest.java`의 테스트
시나리오와 대응되는 케이스 + 5개 호환성 규칙 전부에 대한 경계값 테스트를 작성합니다:

- 정상 조합 → PASS
- 제한조건 2의 4개 케이스 각각 → FAIL + 정확한 사유 메시지
- 제한조건 1(Bosch 제동장치 + 비Bosch 조향장치) → FAIL + 정확한 사유 메시지
- 고장난 엔진(`Engine.BROKEN`) 선택 시 RUN 결과 → "움직이지 않습니다" 메시지, 호환성 규칙과 무관하게 항상 실패
- 잘못된 범위/숫자가 아닌 입력 → 에러 메시지 후 같은 단계 유지 (재입력 루프)
- `0` 입력으로 이전 단계 복귀, `Run_Test` 단계에서 `0` 입력 시 처음으로 복귀
- `exit` 입력 시 정상 종료

`TestableIO`에 입력 리스트를 주입하고 누적된 출력 문자열에 대해 `assert "..." in output` 형태로 검증합니다
(v2의 `AssembleTestable.run(String[] inputs)`와 동일한 방식).

## 예상 파일 구조 변경

- `python/assemble.py` — `Wizard`/`ConsoleIO`와 `main()` 진입점만 남김 (얇은 조립/실행 계층)
- `python/car_domain.py` (신규) — `CarType`/`Engine`/`BrakeSystem`/`SteeringSystem` enum, `CarSelection`,
  `CompatibilityRule`, `RULES`, `find_violation()`
- `python/io_backend.py` (신규) — `AssembleIO` 프로토콜, `ConsoleIO`, `TestableIO`
- `python/test_assemble.py` (신규) — pytest 테스트

기존 `python/assemble.py` 하나만 있던 것을 역할별로 분리하되, 실행 명령(`python python/assemble.py`)은 동일하게
유지되도록 `assemble.py`에 `if __name__ == "__main__":` 진입점을 남깁니다.

## 검증 방법

1. `python python/assemble.py`를 실행해 기존과 동일한 메뉴/에러 메시지/RUN/Test 출력이 나오는지 수동으로 확인
   (정상 조합 1회, 제한조건 2 위반 1회, 제한조건 1 위반 1회, 고장난 엔진 1회, 뒤로가기/`exit` 동작 확인).
2. `pytest python/test_assemble.py -v`로 새로 작성한 유닛 테스트가 모두 통과하는지 확인.
3. 리팩토링 전후 출력 문자열이 완전히 동일한지(문구 변경 없음) 최소 1개 시나리오에 대해 리팩토링 전 버전과
   diff 비교.

## 범위에 대한 참고

이번 계획은 **Python 구현(`python/assemble.py`)에 한정**됩니다. `cpp/`, `java/`(원본), `v2/`는 이번 범위에
포함하지 않으며, 필요 시 별도 계획으로 다룹니다. 다만 여기서 도입하는 "규칙 테이블 단일화 + I/O 인터페이스
분리 + Enum 기반 도메인 모델" 패턴은 추후 다른 언어에도 동일하게 적용 가능한 참고 구조로 남습니다.

---

## 2차 리팩토링 대상 (1차 완료 후 재점검)

1차 리팩토링(`car_domain.py`/`io_backend.py`/`Wizard` 도입, 커밋 `c449038`/`c095365`/`628af91`/`97a56d0`)
결과물을 다시 점검해 추가로 개선할 부분을 찾았습니다. 아래 항목은 아직 미구현이며, **각 항목마다 먼저
`test_assemble.py`(또는 신규 테스트 파일)에 해당 동작을 고정하는 테스트를 추가/보강한 뒤, 그 테스트를 통과시키는
방식으로 구현하고, 리팩토링 전후 출력이 100% 동일한지 확인**하는 순서로 진행합니다 (TDD 방식).

### 2-1) 부품 표시 이름(label) 중복 정의 제거

`_select_car_type`/`_select_engine`/`_select_brake`/`_select_steering`과 `_run_produced_car`가 각각 별도의
이름 매핑 딕셔너리(`{CarType.SEDAN: "Sedan", ...}` 등)를 중복 정의하고 있습니다(`assemble.py`). 같은 Enum의
표시 이름이 코드 여러 곳에 흩어져 있어, 이름을 하나 바꾸려면 여러 곳을 함께 고쳐야 합니다.

- **개선 방향**: `car_domain.py`에 Enum별 표시 이름을 한 곳에서 정의하는 매핑(예: `CAR_TYPE_LABELS`,
  `ENGINE_LABELS` 등, 혹은 Enum에 `label` 프로퍼티 추가)을 만들고, `assemble.py`의 모든 위치에서 이를 재사용.
- **테스트**: 기존 `test_assemble.py`의 출력 문자열 검증(예: `"차량 타입으로 Sedan을 선택하셨습니다."`,
  `"Car Type : Sedan"`)이 리팩토링 전후 동일하게 통과하는지로 검증 가능 (별도 신규 테스트는 "고장난 엔진" 라벨의
  특수 케이스만 별도로 명시적 케이스 추가 권장).

### 2-2) `_is_valid_range`의 반복적인 if 블록을 테이블화

현재 5개 단계에 대해 `(최소값, 최대값, 에러메시지)`를 각각 하드코딩한 `if` 블록이 반복됩니다(`assemble.py`
`_is_valid_range`). 새 단계를 추가하면 이 함수에도 매번 새 `if` 블록을 추가해야 합니다.

- **개선 방향**: `step -> (min, max, error_message)` 테이블(dict 또는 list)을 만들어 `_is_valid_range`를
  테이블 조회 한 줄로 축소.
- **테스트**: 기존 5개 범위 에러 메시지 테스트(`test_out_of_range_input_shows_error_and_stays_on_step` 등)를
  5개 단계 전부에 대해 파라미터화(pytest `@pytest.mark.parametrize`)하여 보강한 뒤 리팩토링.

### 2-3) 단계별 로직이 3곳(`_show_menu`/`_is_valid_range`/`_advance`)에 분산됨

동일한 `step` 상수를 기준으로 한 `if/elif` 분기가 `_show_menu`, `_is_valid_range`, `_advance` 세 군데에
중복 존재합니다. 새로운 단계(예: 옵션 부품 추가)를 넣으려면 세 함수를 모두 수정해야 하므로 확장성이 떨어집니다.

- **개선 방향**: 각 단계를 하나의 `Step` 객체(메뉴 출력 함수, 유효 범위, 선택 처리 함수, 다음 단계)로 캡슐화한
  뒤 `steps: list[Step]`로 순회하도록 `Wizard`를 재구성. (plan.md 1차 계획의 "부품 선택 리스트 순회" 아이디어를
  실제로 완성하는 단계)
- **테스트**: 기존 `test_assemble.py`의 전체 시나리오 테스트(정상 흐름, 뒤로가기, 재시작)가 리팩토링 전후
  동일하게 통과해야 함 — 이 항목은 구조 변경 폭이 크므로 리팩토링 전 반드시 전체 테스트가 그린 상태인지 먼저
  확인하고 진행.

### 2-4) 단계(step) 매직 정수 상수를 `IntEnum`으로 교체

`CAR_TYPE_Q = 0` 등 5개 상수가 여전히 일반 `int` 상수입니다. `car_domain.py`의 다른 Enum들과 달리 타입
안전성이 없어, 실수로 임의의 정수를 대입해도 오류가 나지 않습니다.

- **개선 방향**: `class Step(IntEnum): CAR_TYPE = 0; ENGINE = 1; ...`으로 교체. `self.step` 비교/대입 로직은
  그대로 유지되므로 동작 변경 없이 타입만 강화됨.
- **테스트**: 기존 테스트 전부가 그대로 통과해야 함 (순수 내부 리팩토링이라 새 테스트 케이스 불필요, 회귀
  테스트로 충분).

### 진행 순서 제안

2-1 → 2-2 → 2-4 → 2-3 순으로 진행하는 것을 권장합니다 (영향 범위가 작고 독립적인 항목부터 처리하고, 구조
변경 폭이 가장 큰 2-3을 마지막에 진행). 각 항목은 별도 커밋으로 분리합니다.
