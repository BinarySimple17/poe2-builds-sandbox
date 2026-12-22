"""Persistent client-side pacing for Trade2 search requests.

GGG publishes IP limits such as ``5:10, 15:60, 30:300, 600:21600`` (max
requests per sliding window in seconds).  We enforce every window independently
with a small reserve under GGG's caps, so short bursts are allowed when all
windows have room and longer pauses happen only when a specific window fills.

State is persisted so a fresh process does not forget recent requests.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

# GGG search limits are 5/10s, 15/60s, 30/300s and 600/21600s.
# Keep a small reserve in both request count and window length.
DEFAULT_WINDOWS: tuple[tuple[int, float], ...] = (
    (4, 10.0),
    (12, 60.0),
    (25, 300.0),
    (540, 21600.0),
)
DEFAULT_RATE_LIMITS = ",".join(f"{n}:{int(w)}" for n, w in DEFAULT_WINDOWS)
DEFAULT_SAFETY_BUFFER = 0.5


def parse_rate_windows(value: str) -> tuple[tuple[int, float], ...]:
    """Parse ``"limit:seconds,limit:seconds,..."`` into a tuple of windows."""
    windows: list[tuple[int, float]] = []
    for part in str(value).replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            limit_s, window_s = part.split(":", 1)
            limit = int(limit_s.strip())
            window = float(window_s.strip())
        except ValueError as exc:
            raise ValueError(f"invalid rate limit {part!r}; expected limit:seconds") from exc
        if limit <= 0 or window <= 0:
            raise ValueError(f"invalid rate limit {part!r}; both values must be positive")
        windows.append((limit, window))
    if not windows:
        raise ValueError("at least one rate limit window is required")
    return tuple(sorted(windows, key=lambda item: item[1]))


class TradeSearchPacer:
    def __init__(
        self,
        *,
        windows: tuple[tuple[int, float], ...] | list[tuple[int, float]] | None = None,
        safety_buffer: float = DEFAULT_SAFETY_BUFFER,
        state_path: str | Path | None = None,
        clock=time.time,
        sleep=time.sleep,
        log=print,
    ):
        self.windows = tuple(windows) if windows is not None else DEFAULT_WINDOWS
        if not self.windows:
            raise ValueError("at least one rate limit window is required")
        for limit, window in self.windows:
            if int(limit) <= 0 or float(window) <= 0:
                raise ValueError("rate limit windows must be positive")
        self.windows = tuple(
            sorted(((int(limit), float(window)) for limit, window in self.windows),
                   key=lambda item: item[1])
        )
        self.safety_buffer = float(safety_buffer)
        self.state_path = Path(state_path) if state_path else None
        self._clock = clock
        self._sleep = sleep
        self._log = log
        self._max_window = max(window for _, window in self.windows)
        self._times: list[float] = self._load()

    def _load(self) -> list[float]:
        if not self.state_path or not self.state_path.is_file():
            return []
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            times = [float(t) for t in data.get("times", [])]
        except (OSError, ValueError, TypeError, AttributeError):
            return []
        now = self._clock()
        cutoff = now - self._max_window - self.safety_buffer
        return sorted(t for t in times if t > cutoff)

    def _save(self) -> None:
        if not self.state_path:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_text(
                json.dumps({"times": self._times}), encoding="utf-8"
            )
        except OSError:
            pass

    def _prune(self, now: float) -> None:
        cutoff = now - self._max_window - self.safety_buffer
        self._times = [t for t in self._times if t > cutoff]

    def _window_wait(self, now: float, limit: int, window: float) -> float:
        cutoff = now - (window + self.safety_buffer)
        relevant = [t for t in self._times if t > cutoff]
        if len(relevant) < limit:
            return 0.0
        # The oldest request among the most recent ``limit`` must leave the window.
        expire_at = relevant[-limit] + window + self.safety_buffer
        return max(0.0, expire_at - now)

    def wait(self) -> float:
        """Block until the next search request fits all configured windows."""
        total_slept = 0.0
        while True:
            now = self._clock()
            self._prune(now)
            waits = []
            for limit, window in self.windows:
                wait_s = self._window_wait(now, limit, window)
                if wait_s > 0:
                    waits.append((wait_s, limit, window))
            if not waits:
                break
            wait_s, _, _ = max(waits, key=lambda item: item[0])
            if wait_s > 0.05:
                limits = ", ".join(
                    f"{lim}/{int(win)}s" for _, lim, win in waits
                )
                self._log(
                    f"Trade2 pacer: pause {wait_s:.1f}s (limits {limits})"
                )
            self._sleep(wait_s)
            total_slept += wait_s
        now = self._clock()
        self._times.append(now)
        self._prune(now)
        self._save()
        return total_slept
