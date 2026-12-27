"""Clock utilities for round timing with pause support."""

from __future__ import annotations

import time
from typing import Callable


class RoundClock:
    """Tracks elapsed round time while excluding paused intervals."""

    def __init__(self, time_fn: Callable[[], float] = time.perf_counter) -> None:
        self._time_fn = time_fn
        self._started_at: float | None = None
        self._paused_at: float | None = None
        self._paused_total: float = 0.0

    @property
    def is_running(self) -> bool:
        return self._started_at is not None

    @property
    def is_paused(self) -> bool:
        return self._paused_at is not None

    def start(self) -> float:
        """Start (or restart) the clock and return logical round time 0.0."""
        self._started_at = self._time_fn()
        self._paused_at = None
        self._paused_total = 0.0
        return 0.0

    def pause(self) -> None:
        """Freeze the clock if running and not already paused."""
        if self._started_at is not None and self._paused_at is None:
            self._paused_at = self._time_fn()

    def resume(self) -> None:
        """Resume the clock and accumulate the paused duration."""
        if self._paused_at is not None:
            self._paused_total += max(0.0, self._time_fn() - self._paused_at)
            self._paused_at = None

    def now(self) -> float:
        """Return elapsed active seconds since start()."""
        if self._started_at is None:
            return 0.0
        if self._paused_at is not None:
            return max(0.0, self._paused_at - self._started_at - self._paused_total)
        return max(0.0, self._time_fn() - self._started_at - self._paused_total)


class FakeClock:
    """Deterministic manual clock for headless unit tests."""

    def __init__(self, initial: float = 0.0) -> None:
        self.current = initial

    def __call__(self) -> float:
        return self.current

    def advance(self, seconds: float) -> float:
        self.current += seconds
        return self.current
