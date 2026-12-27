"""Round session controller coordinating 3D camera, mode, timer, and shot log."""

from __future__ import annotations

from datetime import datetime, timezone

from aim_trainer.core.camera import Camera
from aim_trainer.core.clock import RoundClock
from aim_trainer.core.scoring import SessionResult, ShotRecord
from aim_trainer.core.target import Target
from aim_trainer.modes.base import GameMode


class Session:
    """Owns the active 3D game mode, FPS camera, round timer, and shot log."""

    def __init__(
        self,
        mode: GameMode,
        duration_s: float = 30.0,
        clock: RoundClock | None = None,
        camera: Camera | None = None,
    ) -> None:
        self.mode = mode
        self.duration_s = duration_s
        self.clock = clock or RoundClock()
        self.camera = camera or Camera()
        self.shots: list[ShotRecord] = []
        self.started_at_iso: str = ""
        self._started = False

    @property
    def targets(self) -> list[Target]:
        return self.mode.targets

    @property
    def is_paused(self) -> bool:
        return self.clock.is_paused

    @property
    def elapsed_s(self) -> float:
        return self.clock.now()

    @property
    def remaining_s(self) -> float:
        return max(0.0, self.duration_s - self.elapsed_s)

    @property
    def is_finished(self) -> bool:
        return self._started and self.elapsed_s >= self.duration_s

    def start(self) -> None:
        """Start the round clock, reset camera orientation, and initialize mode."""
        self.shots.clear()
        self.camera.reset_orientation()
        self.started_at_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        now = self.clock.start()
        self._started = True
        self.mode.start(now)

    def pause(self) -> None:
        self.clock.pause()

    def resume(self) -> None:
        self.clock.resume()

    def look(self, dx: float, dy: float) -> None:
        """Rotate the 3D camera from relative mouse delta when active."""
        if not self._started or self.is_paused or self.is_finished:
            return
        self.camera.rotate(dx, dy)

    def update(self, dt: float, held: bool) -> None:
        """Advance mode simulation when active and not paused or finished."""
        if not self._started or self.is_paused or self.is_finished:
            return
        self.mode.update(
            dt,
            self.clock.now(),
            self.camera.origin,
            self.camera.forward(),
            held,
        )

    def click(self) -> ShotRecord | None:
        """Fire a shot along the center crosshair ray and log any ShotRecord."""
        if not self._started or self.is_paused or self.is_finished:
            return None
        record = self.mode.click(
            self.camera.origin,
            self.camera.forward(),
            self.clock.now(),
        )
        if record is not None:
            self.shots.append(record)
        return record

    def result(self) -> SessionResult:
        """Build the final SessionResult from the mode."""
        res = self.mode.result(min(self.clock.now(), self.duration_s))
        return SessionResult(
            mode=res.mode,
            difficulty=res.difficulty,
            duration_s=self.duration_s,
            score=res.score,
            hits=res.hits,
            clicks=res.clicks,
            accuracy=res.accuracy,
            mean_time_ms=res.mean_time_ms,
            mean_offset_deg=res.mean_offset_deg,
            tracking_pct=res.tracking_pct,
            shots=list(self.shots),
            started_at=self.started_at_iso,
        )
