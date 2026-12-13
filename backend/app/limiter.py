import threading
import time
from collections import deque


class AttemptLimiter:
    """Başarısız denemeleri bellekte sayar. Tek API süreci içindir; süreç yeniden başlarsa sıfırlanır."""

    def __init__(self, attempts: int = 5, window: float = 900, capacity: int = 10_000):
        self.attempts, self.window, self.capacity = attempts, window, capacity
        self.failures: dict[str, deque[float]] = {}
        self.lock = threading.Lock()

    def retry_after(self, key: str) -> int:
        """Yeni deneme için beklenecek saniye; deneme serbestse 0."""
        with self.lock:
            times = self._recent(key)
            return int(times[0] + self.window - time.monotonic()) + 1 if len(times) >= self.attempts else 0

    def fail(self, key: str) -> None:
        with self.lock:
            times = self._recent(key)
            times.append(time.monotonic())
            self.failures.pop(key, None)
            if len(self.failures) >= self.capacity:
                self.failures.pop(next(iter(self.failures)))
            self.failures[key] = times

    def clear(self, key: str) -> None:
        with self.lock:
            self.failures.pop(key, None)

    def _recent(self, key: str) -> deque[float]:
        times = self.failures.get(key, deque())
        while times and times[0] <= time.monotonic() - self.window:
            times.popleft()
        return times
