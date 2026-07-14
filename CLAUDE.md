# CLAUDE.md

이 파일은 이 저장소에서 작업하는 Claude Code(claude.ai/code)에게 제공하는 가이드입니다.

## 프로젝트 개요

이 저장소는 **리팩토링 연습용 프로젝트**이며, 실제 프로덕션 애플리케이션이 아닙니다. 프로그램 자체는 콘솔 기반의
"자동차 조립" 마법사로, 사용자에게 차량 타입, 엔진, 제동장치, 조향장치를 순서대로 선택하게 한 뒤, 그 조합이
호환 가능한지 검사하고, 이후 "RUN"(동작) 또는 "Test"(테스트)를 선택할 수 있게 합니다.

동일한 프로그램 로직이 여러 언어와 여러 리팩토링 단계로 반복 구현되어 있어, "리팩토링 전"과 "리팩토링 후"를
비교할 수 있습니다:

- `cpp/assemble.cpp` — 원본 C 스타일 구현 (단일 `main`, 전역 `stack[]` 배열, `printf` 기반).
- `java/assemble.java` — C++ 버전을 그대로 옮긴 Java 구현 (단일 클래스, static 필드, `Scanner` 사용).
- `python/assemble.py` — 그대로 옮긴 Python 구현 (모듈 레벨 전역 변수 `q0`~`q4` 사용).
- `v2/` — Java 구현을 **테스트 가능하도록 리팩토링**한 버전 (아래 참고).

이 저장소에는 공통 빌드 도구가 없습니다 (CMake/Makefile, Maven/Gradle, `requirements.txt`/`package.json` 등이
없음). 각 언어의 소스는 해당 언어의 표준 툴체인으로 직접 컴파일/실행합니다.

이 프로젝트의 제약조건과 추가 리팩토링 목표는 사용자가 추후 별도로 제공할 예정입니다 — 현재의 `v2/` 설계는
최종 목표가 아니라 개선해 나갈 기준선(baseline)으로 취급하세요.

## 요구사항 명세 (기능 단위 3단계)

현재 코드는 5개의 평평한(flat) 단계(`CarType_Q → Engine_Q → BrakeSystem_Q → SteeringSystem_Q → Run_Test`)로
구현되어 있지만, 원래 요구사항은 아래 **3개의 논리적 단계**로 구성됩니다. 리팩토링 시 이 3단계 구분을
기준으로 책임을 분리하는 것을 목표로 삼아야 합니다:

1. **자동차 타입을 선택한다** — 세단(Sedan), 에스유브이(SUV), 트럭(Truck) 중 선택.
2. **자동차에 들어갈 부품을 선택한다** — 엔진, 제동장치, 조향장치를 각각 선택.
3. **완성된 차량을 테스트한다** — 선택한 부품 조합이 해당 자동차 타입에 사용 가능한지 검사한다
   (호환성 규칙은 아래 "도메인 로직" 절 참고).

즉, "부품 선택"(2단계)은 엔진/제동장치/조향장치라는 3개의 하위 선택으로 이루어진 하나의 개념적 단계이고,
"테스트"(3단계)는 RUN과 Test 두 동작을 포함하되 핵심은 선택된 부품 조합의 호환성 검사입니다. 추가 제약조건과
정보는 사용자가 계속 제공할 예정이므로, 이 구조를 기준선으로 삼아 계속 갱신하세요.

## 자주 사용하는 명령어

**C++** (`cpp/assemble.cpp`):
```sh
g++ -o assemble cpp/assemble.cpp
./assemble
```
참고: 이 파일에는 `#ifdef _DEBUG` 분기가 있어서, `_DEBUG`가 정의된 경우 콘솔 프로그램 대신 GoogleMock/GoogleTest
기반 `main()`이 컴파일됩니다. 이 분기를 사용하려면 `gmock`/`gtest` 라이브러리 링크가 필요합니다.

**Java (원본)** (`java/assemble.java`):
```sh
javac java/assemble.java -d out
java -cp out Assemble
```

**Python** (`python/assemble.py`):
```sh
python python/assemble.py
```

**Java v2 (리팩토링 + 단위 테스트)** (`v2/`):
```sh
# 대화형 콘솔 앱 실행
javac v2/Assemble.java v2/AssembleConsole.java v2/Main.java -d out
java -cp out Main

# JUnit 5 테스트 컴파일 및 실행 (junit-platform-console-standalone 이 classpath에 필요)
javac -cp junit-platform-console-standalone.jar v2/*.java -d out
java -jar junit-platform-console-standalone.jar -cp out -c UnitTest
```
저장소에는 JUnit jar나 의존성 매니페스트가 포함되어 있지 않으므로, `v2/UnitTest.java`를 실행하려면
`junit-platform-console-standalone.jar`(예: Maven Central에서 다운로드)를 로컬에 준비해야 합니다.

## 아키텍처

### 도메인 로직 (네 가지 구현 모두 동일)

네 가지 구현 모두 동일한 상태 머신과 비즈니스 규칙을 그대로 담고 있습니다:

- **단계(Step)**: `CarType_Q(0) → Engine_Q(1) → BrakeSystem_Q(2) → SteeringSystem_Q(3) → Run_Test(4)` 순서이며,
  `CarType_Q`를 제외한 모든 단계에서 입력값 `0`은 한 단계 뒤로 돌아가고, `Run_Test` 단계에서 `0`은 `CarType_Q`로
  되돌아갑니다.
- **선택지**: 차량 타입(`SEDAN/SUV/TRUCK`), 엔진(`GM/TOYOTA/WIA`, 그리고 "고장난 엔진" 옵션 `4`),
  제동장치(`MANDO/CONTINENTAL/BOSCH`), 조향장치(`BOSCH/MOBIS`).
- **호환성 불가 규칙** (`isValidCheck`/`is_valid_check`), RUN/Test 실행 전에 검사됨. 각 규칙은 "해당 제조사가
  그 차량 타입/부품용 제품을 만들지 않는다"는 사업적 제약을 모델링한 것입니다 (제한조건 1, 2):
  - **제한조건 1**: Bosch 제동장치를 사용했다면 조향장치도 반드시 Bosch여야 한다 (타사 제품과 호환 불가)
    → Bosch 제동장치 + Bosch가 아닌 조향장치 → 불가
  - **제한조건 2**:
    - Continental은 Sedan용 제동장치를 만들지 않음 → Sedan + Continental 제동장치 → 불가
    - Toyota는 SUV용 엔진을 만들지 않음 → SUV + Toyota 엔진 → 불가
    - WIA는 Truck용 엔진을 만들지 않음 → Truck + WIA 엔진 → 불가
    - Mando는 Truck용 제동장치를 만들지 않음 → Truck + Mando 제동장치 → 불가
- "고장난 엔진"(`Engine == 4`)을 선택하면, 위 호환성 규칙과 무관하게 RUN 시 자동차가 움직이지 않는다고 출력됩니다.
- `RUN`은 조립된 자동차의 부품 구성과 동작 여부를 출력하고, `Test`는 동일한 호환성 규칙에 대해 PASS/FAIL과
  실패 시 한국어 사유를 출력합니다.

비즈니스 규칙을 변경할 때는 사용자가 별도로 지시하지 않는 한 `cpp/`, `java/`, `python/`, `v2/` 전체에서 일관성을
유지해야 합니다 — 동일한 로직을 여러 구현으로 비교하는 것이 이 저장소의 핵심 목적이기 때문입니다.

### `v2/` 리팩토링 구조

`v2/`는 원본 단일 클래스 Java 구현을 **템플릿 메서드(Template Method) 패턴**으로 분리하여, 실제 콘솔 입출력이나
실제 `Thread.sleep` 지연 없이도 핵심 로직을 단위 테스트할 수 있게 만들었습니다:

- `Assemble.java` — 모든 상태 머신/비즈니스 로직(`execute()`)을 담은 추상 기반 클래스. 입출력은
  `protected abstract` 훅(`print`, `println`, `readLine`, `clear`, `delay`)으로 추상화되어 있습니다.
- `AssembleConsole.java` — 위 훅들을 실제 `System.out`/`Scanner`/`Thread.sleep`에 연결한 구체 서브클래스.
  `Main.java`를 통해 대화형 실행에 사용되는 진입점입니다.
- `AssembleTestable.java` — 미리 준비된 입력 배열/문자열을 `readLine()`을 통해 순서대로 공급하고, 모든 출력을
  실제로 출력하는 대신 `StringBuilder`에 담아 반환하는 구체 서브클래스. `clear`/`delay`는 아무 동작도 하지 않는
  no-op으로 구현되어 있습니다. `run(String[] inputs)` / `run(String input)`은 캡처된 전체 출력을 하나의
  문자열로 반환합니다.
- `UnitTest.java` — 미리 스크립트로 작성한 입력 시퀀스로 `AssembleTestable`을 구동하고, 반환된 출력 문자열에
  특정 부분 문자열(예: `"자동차 부품 조합 테스트 결과 : PASS"`나 특정 호환성 실패 메시지)이 포함되는지 검증하는
  JUnit 5 테스트.
- `Main.java` — `AssembleConsole`을 실행하는 단순한 진입점.

이 테스트 시임(test seam) 패턴(추상 핵심 로직 + 콘솔 서브클래스 + 테스트용 인메모리 서브클래스)은, 향후
C++/Python 버전에도 테스트 가능성을 확장하는 리팩토링을 진행할 경우 참고할 기준 형태입니다.
