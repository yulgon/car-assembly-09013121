from dataclasses import dataclass
from enum import IntEnum
from typing import Callable

from car_domain import (
    BRAKE_RUN_LABELS,
    BRAKE_SELECT_LABELS,
    CAR_TYPE_LABELS,
    ENGINE_LABELS,
    STEERING_RUN_LABELS,
    STEERING_SELECT_LABELS,
    BrakeSystem,
    CarSelection,
    CarType,
    Engine,
    SteeringSystem,
    find_violation,
)
from io_backend import AssembleIO, ConsoleIO


class Step(IntEnum):
    """마법사 진행 단계 (차량 부품 도메인이 아니라 화면 흐름을 나타냄)."""

    CAR_TYPE = 0
    ENGINE = 1
    BRAKE_SYSTEM = 2
    STEERING_SYSTEM = 3
    RUN_TEST = 4


VALID_RANGES = {
    Step.CAR_TYPE: (1, 3, "ERROR :: 차량 타입은 1 ~ 3 범위만 선택 가능"),
    Step.ENGINE: (0, 4, "ERROR :: 엔진은 1 ~ 4 범위만 선택 가능"),
    Step.BRAKE_SYSTEM: (0, 3, "ERROR :: 제동장치는 1 ~ 3 범위만 선택 가능"),
    Step.STEERING_SYSTEM: (0, 2, "ERROR :: 조향장치는 1 ~ 2 범위만 선택 가능"),
    Step.RUN_TEST: (0, 2, "ERROR :: Run 또는 Test 중 하나를 선택 필요"),
}


@dataclass(frozen=True)
class StepDef:
    """'선택형' 단계(차량 타입/엔진/제동장치/조향장치) 하나를 표현.

    Run_Test 단계는 선택이 아니라 RUN/Test 분기이므로 이 구조에 억지로 끼워맞추지 않고 별도 처리한다.
    """

    show_menu: Callable[[], None]
    select: Callable[[int], None]
    next_step: "Step"


class Wizard:
    """3단계 흐름: 차량 타입 선택 -> 부품 선택(엔진/제동장치/조향장치) -> 완성 차량 테스트."""

    def __init__(self, io: AssembleIO):
        self.io = io
        self.selection = CarSelection()
        self.step = Step.CAR_TYPE

        self._step_defs = {
            Step.CAR_TYPE: StepDef(
                self._show_car_type_menu, self._select_car_type, Step.ENGINE
            ),
            Step.ENGINE: StepDef(
                self._show_engine_menu, self._select_engine, Step.BRAKE_SYSTEM
            ),
            Step.BRAKE_SYSTEM: StepDef(
                self._show_brake_menu, self._select_brake, Step.STEERING_SYSTEM
            ),
            Step.STEERING_SYSTEM: StepDef(
                self._show_steering_menu, self._select_steering, Step.RUN_TEST
            ),
        }

    def run(self) -> None:
        self.selection = CarSelection()
        self.step = Step.CAR_TYPE

        while True:
            self.io.clear()
            self._show_menu()
            self.io.print("INPUT > ")

            buf = self.io.read_line()
            if buf is None:
                break

            buf = buf.strip()

            if buf == "exit":
                self.io.println("바이바이")
                break

            try:
                answer = int(buf)
            except ValueError:
                self.io.println("ERROR :: 숫자만 입력 가능")
                self.io.delay(800)
                continue

            if not self._is_valid_range(answer):
                self.io.delay(800)
                continue

            if answer == 0:
                if self.step == Step.RUN_TEST:
                    self.step = Step.CAR_TYPE
                elif self.step > Step.CAR_TYPE:
                    self.step -= 1
                continue

            self._advance(answer)

    # ---- 1) 차량 타입 선택 / 2) 부품 선택 / 3) 완성 차량 테스트 진행 ----

    def _advance(self, answer: int) -> None:
        step_def = self._step_defs.get(self.step)

        if step_def is not None:
            step_def.select(answer)
            self.io.delay(800)
            self.step = step_def.next_step
            return

        # Step.RUN_TEST: 선택형 단계가 아니라 RUN/Test 분기이므로 별도 처리
        if answer == 1:
            self._run_produced_car()
            self.io.delay(2000)
        elif answer == 2:
            self.io.println("Test...")
            self.io.delay(1500)
            self._test_produced_car()
            self.io.delay(2000)

    # ---- 화면 출력 ----

    def _show_menu(self) -> None:
        step_def = self._step_defs.get(self.step)

        if step_def is not None:
            step_def.show_menu()
        else:
            self._show_run_test_menu()

        self.io.println("===============================")

    def _show_car_type_menu(self) -> None:
        self.io.println("        ______________")
        self.io.println("       /|            |")
        self.io.println("  ____/_|_____________|____")
        self.io.println(" |                      O  |")
        self.io.println(" '-(@)----------------(@)--'")
        self.io.println("===============================")
        self.io.println("어떤 차량 타입을 선택할까요?")
        self.io.println("1. Sedan")
        self.io.println("2. SUV")
        self.io.println("3. Truck")

    def _show_engine_menu(self) -> None:
        self.io.println("어떤 엔진을 탑재할까요?")
        self.io.println("0. 뒤로가기")
        self.io.println("1. GM")
        self.io.println("2. TOYOTA")
        self.io.println("3. WIA")
        self.io.println("4. 고장난 엔진")

    def _show_brake_menu(self) -> None:
        self.io.println("어떤 제동장치를 선택할까요?")
        self.io.println("0. 뒤로가기")
        self.io.println("1. MANDO")
        self.io.println("2. CONTINENTAL")
        self.io.println("3. BOSCH")

    def _show_steering_menu(self) -> None:
        self.io.println("어떤 조향장치를 선택할까요?")
        self.io.println("0. 뒤로가기")
        self.io.println("1. BOSCH")
        self.io.println("2. MOBIS")

    def _show_run_test_menu(self) -> None:
        self.io.println("멋진 차량이 완성되었습니다.")
        self.io.println("0. 처음 화면으로 돌아가기")
        self.io.println("1. RUN")
        self.io.println("2. Test")

    # ---- 입력 검증 ----

    def _is_valid_range(self, answer: int) -> bool:
        min_value, max_value, error_message = VALID_RANGES[self.step]

        if min_value <= answer <= max_value:
            return True

        self.io.println(error_message)
        return False

    # ---- 2) 부품 선택 ----

    def _select_car_type(self, answer: int) -> None:
        self.selection.car_type = CarType(answer)
        name = CAR_TYPE_LABELS[self.selection.car_type]
        self.io.println(f"차량 타입으로 {name}을 선택하셨습니다.")

    def _select_engine(self, answer: int) -> None:
        self.selection.engine = Engine(answer)

        if self.selection.engine == Engine.BROKEN:
            self.io.println("고장난 엔진을 선택하셨습니다.")
            return

        name = ENGINE_LABELS[self.selection.engine]
        self.io.println(f"{name} 엔진을 선택하셨습니다.")

    def _select_brake(self, answer: int) -> None:
        self.selection.brake = BrakeSystem(answer)
        name = BRAKE_SELECT_LABELS[self.selection.brake]
        self.io.println(f"{name} 제동장치를 선택하셨습니다.")

    def _select_steering(self, answer: int) -> None:
        self.selection.steering = SteeringSystem(answer)
        name = STEERING_SELECT_LABELS[self.selection.steering]
        self.io.println(f"{name} 조향장치를 선택하셨습니다.")

    # ---- 3) 완성 차량 테스트 ----

    def _run_produced_car(self) -> None:
        violation = find_violation(self.selection)

        if violation is not None:
            self.io.println("자동차가 동작되지 않습니다")
            return

        if self.selection.engine == Engine.BROKEN:
            self.io.println("엔진이 고장나있습니다.")
            self.io.println("자동차가 움직이지 않습니다.")
            return

        self.io.println(f"Car Type : {CAR_TYPE_LABELS[self.selection.car_type]}")
        self.io.println(f"Engine   : {ENGINE_LABELS[self.selection.engine]}")
        self.io.println(f"Brake    : {BRAKE_RUN_LABELS[self.selection.brake]}")
        self.io.println(f"Steering : {STEERING_RUN_LABELS[self.selection.steering]}")
        self.io.println("자동차가 동작됩니다.")

    def _test_produced_car(self) -> None:
        violation = find_violation(self.selection)

        if violation is not None:
            self.io.println(f"FAIL\n{violation.reason}")
        else:
            self.io.println("PASS")


def main() -> None:
    Wizard(ConsoleIO()).run()


if __name__ == "__main__":
    main()
