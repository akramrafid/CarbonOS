"""Stop a process of its own between two pieces of work: SIGTERM and SIGINT set a mark, the loop looks at it.

Not a threading.Event: its set() takes a lock that the interrupted wait() of the same thread may hold, and the process then waits
for itself for ever. Seen on 25 December 2026 in the timer process (P09-R01).
"""
import signal
import time

SLICE_S = 0.25


class Stop:
    def __init__(self):
        self._asked = False

    def set(self) -> None:
        self._asked = True

    def clear(self) -> None:
        self._asked = False

    def is_set(self) -> bool:
        return self._asked

    def wait(self, seconds: float) -> bool:
        """Sleep, but notice the mark within a quarter of a second."""
        end = time.monotonic() + seconds
        while not self._asked and (left := end - time.monotonic()) > 0:
            time.sleep(min(left, SLICE_S))
        return self._asked

    def on_signals(self) -> None:
        for name in (signal.SIGINT, signal.SIGTERM):
            signal.signal(name, lambda *_: self.set())
