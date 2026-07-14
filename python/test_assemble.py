import pytest

from assemble import Wizard
from io_backend import TestableIO


def run(inputs):
    io = TestableIO(inputs)
    Wizard(io).run()
    return io.get_output()


def test_normal_combination_passes():
    output = run(["1", "1", "1", "1", "2", "exit"])  # Sedan/GM/Mando/Bosch
    assert "PASS" in output


def test_sedan_with_continental_fails():
    output = run(["1", "1", "2", "1", "2", "exit"])  # Sedan/GM/Continental/Bosch
    assert "FAIL" in output
    assert "Sedan에는 Continental제동장치 사용 불가" in output


def test_suv_with_toyota_fails():
    output = run(["2", "2", "1", "1", "2", "exit"])  # SUV/Toyota/Mando/Bosch
    assert "FAIL" in output
    assert "SUV에는 TOYOTA엔진 사용 불가" in output


def test_truck_with_wia_fails():
    output = run(["3", "3", "3", "1", "2", "exit"])  # Truck/WIA/Bosch/Bosch
    assert "FAIL" in output
    assert "Truck에는 WIA엔진 사용 불가" in output


def test_truck_with_mando_fails():
    output = run(["3", "1", "1", "1", "2", "exit"])  # Truck/GM/Mando/Bosch
    assert "FAIL" in output
    assert "Truck에는 Mando제동장치 사용 불가" in output


def test_bosch_brake_requires_bosch_steering():
    output = run(["1", "1", "3", "2", "2", "exit"])  # Sedan/GM/Bosch brake/Mobis steering
    assert "FAIL" in output
    assert "Bosch제동장치에는 Bosch조향장치 이외 사용 불가" in output


def test_broken_engine_prevents_run_regardless_of_compatibility():
    output = run(["1", "4", "1", "1", "1", "exit"])  # Sedan/broken engine/Mando/Bosch, RUN
    assert "엔진이 고장나있습니다." in output
    assert "자동차가 움직이지 않습니다." in output


def test_non_numeric_input_shows_error_and_stays_on_step():
    output = run(["abc", "1", "1", "1", "1", "2", "exit"])
    assert "ERROR :: 숫자만 입력 가능" in output
    assert "PASS" in output


def test_out_of_range_input_shows_error_and_stays_on_step():
    output = run(["9", "1", "1", "1", "1", "2", "exit"])
    assert "ERROR :: 차량 타입은 1 ~ 3 범위만 선택 가능" in output
    assert "PASS" in output


@pytest.mark.parametrize(
    "prefix, bad_answer, expected_error",
    [
        ([], "9", "ERROR :: 차량 타입은 1 ~ 3 범위만 선택 가능"),
        (["1"], "9", "ERROR :: 엔진은 1 ~ 4 범위만 선택 가능"),
        (["1", "1"], "9", "ERROR :: 제동장치는 1 ~ 3 범위만 선택 가능"),
        (["1", "1", "1"], "9", "ERROR :: 조향장치는 1 ~ 2 범위만 선택 가능"),
        (["1", "1", "1", "1"], "9", "ERROR :: Run 또는 Test 중 하나를 선택 필요"),
    ],
)
def test_out_of_range_input_per_step(prefix, bad_answer, expected_error):
    output = run([*prefix, bad_answer, "exit"])
    assert expected_error in output


def test_zero_goes_back_one_step():
    # Sedan -> Engine(back to CarType) -> Sedan again -> GM/Mando/Bosch -> Test
    output = run(["1", "0", "1", "1", "1", "1", "2", "exit"])
    assert output.count("차량 타입으로 Sedan을 선택하셨습니다.") == 2
    assert "PASS" in output


def test_zero_at_run_test_restarts_from_car_type():
    output = run(["1", "1", "1", "1", "0", "2", "1", "1", "1", "2", "exit"])
    assert output.count("어떤 차량 타입을 선택할까요?") == 2
    assert "PASS" in output


def test_exit_ends_session():
    output = run(["exit"])
    assert output.endswith("바이바이\n")
