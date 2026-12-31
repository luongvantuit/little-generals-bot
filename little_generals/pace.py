import time

SLOWDOWN = 1.12
LONGEST_PAUSE = 1.0


class Pace:
    def __init__(self, clock=time.monotonic, sleep=time.sleep) -> None:
        self.clock = clock
        self.sleep = sleep
        self._last = clock()

    def restart(self) -> None:
        self._last = self.clock()

    def wait(self) -> None:
        worked = self.clock() - self._last
        self.sleep(min(LONGEST_PAUSE, worked * (SLOWDOWN - 1)))
        self._last = self.clock()
