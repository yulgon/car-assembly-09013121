from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional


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
    car_type: Optional[CarType] = None
    engine: Optional[Engine] = None
    brake: Optional[BrakeSystem] = None
    steering: Optional[SteeringSystem] = None


@dataclass(frozen=True)
class CompatibilityRule:
    is_violated: Callable[[CarSelection], bool]
    reason: str


RULES = [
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


def find_violation(selection: CarSelection) -> Optional[CompatibilityRule]:
    return next((rule for rule in RULES if rule.is_violated(selection)), None)
