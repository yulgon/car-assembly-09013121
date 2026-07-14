import sys
import time
from typing import List, Optional, Protocol

CLEAR_SCREEN = "\033[H\033[2J"


class AssembleIO(Protocol):
    def print(self, msg: str) -> None: ...

    def println(self, msg: str) -> None: ...

    def read_line(self) -> Optional[str]: ...

    def clear(self) -> None: ...

    def delay(self, ms: int) -> None: ...


class ConsoleIO:
    def print(self, msg: str) -> None:
        sys.stdout.write(msg)
        sys.stdout.flush()

    def println(self, msg: str) -> None:
        print(msg)

    def read_line(self) -> Optional[str]:
        try:
            return input()
        except EOFError:
            return None

    def clear(self) -> None:
        sys.stdout.write(CLEAR_SCREEN)
        sys.stdout.flush()

    def delay(self, ms: int) -> None:
        time.sleep(ms / 1000.0)


class TestableIO:
    __test__ = False  # pytest: 클래스 이름이 Test로 시작하지만 테스트 케이스가 아님

    def __init__(self, inputs: List[str]):
        self._inputs = list(inputs)
        self._index = 0
        self.output: List[str] = []

    def print(self, msg: str) -> None:
        self.output.append(msg)

    def println(self, msg: str) -> None:
        self.output.append(msg + "\n")

    def read_line(self) -> Optional[str]:
        if self._index >= len(self._inputs):
            return None

        line = self._inputs[self._index]
        self._index += 1
        return line

    def clear(self) -> None:
        pass

    def delay(self, ms: int) -> None:
        pass

    def get_output(self) -> str:
        return "".join(self.output)
