"""Sliding-window limit on failed logins. In memory, so per API process."""
import threading
import time
from collections import deque

WINDOW_SECONDS = 300
PER_ACCOUNT = 5  # failures for one user id from one address
PER_ADDRESS = 20  # failures from one address across all ids (password spraying)


class LoginLimiter:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._attempts: dict[tuple, deque] = {}

    def _recent(self, key: tuple, now: float) -> deque:
        times = self._attempts.setdefault(key, deque())
        while times and times[0] <= now - WINDOW_SECONDS:
            times.popleft()
        return times

    def acquire(self, address: str, user_id: str) -> int:
        """Count an attempt. Returns 0 if allowed, else seconds to wait.

        Counting before the password check stops parallel guesses slipping through.
        """
        with self._lock:
            now = self._clock()
            if len(self._attempts) > 10_000:  # bound memory under a spray of ids
                for key in [k for k in self._attempts if not self._recent(k, now)]:
                    del self._attempts[key]
            account = self._recent((address, user_id), now)
            total = self._recent((address,), now)
            for times, limit in ((account, PER_ACCOUNT), (total, PER_ADDRESS)):
                if len(times) >= limit:
                    return int(times[0] + WINDOW_SECONDS - now) + 1
            account.append(now)
            total.append(now)
            return 0

    def succeeded(self, address: str, user_id: str) -> None:
        with self._lock:
            self._attempts.pop((address, user_id), None)
            total = self._attempts.get((address,))
            if total:
                total.pop()
