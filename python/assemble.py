from car_domain import (
    BrakeSystem,
    CarSelection,
    CarType,
    Engine,
    SteeringSystem,
    find_violation,
)
from io_backend import AssembleIO, ConsoleIO

CAR_TYPE_Q = 0
ENGINE_Q = 1
BRAKE_SYSTEM_Q = 2
STEERING_SYSTEM_Q = 3
RUN_TEST = 4


class Wizard:
    """3단계 흐름: 차량 타입 선택 -> 부품 선택(엔진/제동장치/조향장치) -> 완성 차량 테스트."""

    def __init__(self, io: AssembleIO):
        self.io = io
        self.selection = CarSelection()
        self.step = CAR_TYPE_Q

    def run(self) -> None:
        self.selection = CarSelection()
        self.step = CAR_TYPE_Q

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
                if self.step == RUN_TEST:
                    self.step = CAR_TYPE_Q
                elif self.step > CAR_TYPE_Q:
                    self.step -= 1
                continue

            self._advance(answer)

    # ---- 1) 차량 타입 선택 / 2) 부품 선택 / 3) 완성 차량 테스트 진행 ----

    def _advance(self, answer: int) -> None:
        if self.step == CAR_TYPE_Q:
            self._select_car_type(answer)
            self.io.delay(800)
            self.step = ENGINE_Q
        elif self.step == ENGINE_Q:
            self._select_engine(answer)
            self.io.delay(800)
            self.step = BRAKE_SYSTEM_Q
        elif self.step == BRAKE_SYSTEM_Q:
            self._select_brake(answer)
            self.io.delay(800)
            self.step = STEERING_SYSTEM_Q
        elif self.step == STEERING_SYSTEM_Q:
            self._select_steering(answer)
            self.io.delay(800)
            self.step = RUN_TEST
        elif self.step == RUN_TEST:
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
        if self.step == CAR_TYPE_Q:
            self._show_car_type_menu()
        elif self.step == ENGINE_Q:
            self._show_engine_menu()
        elif self.step == BRAKE_SYSTEM_Q:
            self._show_brake_menu()
        elif self.step == STEERING_SYSTEM_Q:
            self._show_steering_menu()
        elif self.step == RUN_TEST:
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
        if self.step == CAR_TYPE_Q and not (1 <= answer <= 3):
            self.io.println("ERROR :: 차량 타입은 1 ~ 3 범위만 선택 가능")
            return False
        if self.step == ENGINE_Q and not (0 <= answer <= 4):
            self.io.println("ERROR :: 엔진은 1 ~ 4 범위만 선택 가능")
            return False
        if self.step == BRAKE_SYSTEM_Q and not (0 <= answer <= 3):
            self.io.println("ERROR :: 제동장치는 1 ~ 3 범위만 선택 가능")
            return False
        if self.step == STEERING_SYSTEM_Q and not (0 <= answer <= 2):
            self.io.println("ERROR :: 조향장치는 1 ~ 2 범위만 선택 가능")
            return False
        if self.step == RUN_TEST and not (0 <= answer <= 2):
            self.io.println("ERROR :: Run 또는 Test 중 하나를 선택 필요")
            return False
        return True

    # ---- 2) 부품 선택 ----

    def _select_car_type(self, answer: int) -> None:
        self.selection.car_type = CarType(answer)

        name = {CarType.SEDAN: "Sedan", CarType.SUV: "SUV", CarType.TRUCK: "Truck"}[
            self.selection.car_type
        ]
        self.io.println(f"차량 타입으로 {name}을 선택하셨습니다.")

    def _select_engine(self, answer: int) -> None:
        self.selection.engine = Engine(answer)

        if self.selection.engine == Engine.BROKEN:
            self.io.println("고장난 엔진을 선택하셨습니다.")
            return

        name = {Engine.GM: "GM", Engine.TOYOTA: "TOYOTA", Engine.WIA: "WIA"}[
            self.selection.engine
        ]
        self.io.println(f"{name} 엔진을 선택하셨습니다.")

    def _select_brake(self, answer: int) -> None:
        self.selection.brake = BrakeSystem(answer)

        name = {
            BrakeSystem.MANDO: "MANDO",
            BrakeSystem.CONTINENTAL: "CONTINENTAL",
            BrakeSystem.BOSCH: "BOSCH",
        }[self.selection.brake]
        self.io.println(f"{name} 제동장치를 선택하셨습니다.")

    def _select_steering(self, answer: int) -> None:
        self.selection.steering = SteeringSystem(answer)

        name = {SteeringSystem.BOSCH: "BOSCH", SteeringSystem.MOBIS: "MOBIS"}[
            self.selection.steering
        ]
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

        car_names = {CarType.SEDAN: "Sedan", CarType.SUV: "SUV", CarType.TRUCK: "Truck"}
        engine_names = {Engine.GM: "GM", Engine.TOYOTA: "TOYOTA", Engine.WIA: "WIA"}
        brake_names = {
            BrakeSystem.MANDO: "Mando",
            BrakeSystem.CONTINENTAL: "Continental",
            BrakeSystem.BOSCH: "Bosch",
        }
        steering_names = {SteeringSystem.BOSCH: "Bosch", SteeringSystem.MOBIS: "Mobis"}

        self.io.println(f"Car Type : {car_names[self.selection.car_type]}")
        self.io.println(f"Engine   : {engine_names[self.selection.engine]}")
        self.io.println(f"Brake    : {brake_names[self.selection.brake]}")
        self.io.println(f"Steering : {steering_names[self.selection.steering]}")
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
