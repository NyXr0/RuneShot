"""3D Flick mode: three targets in the range; each hit spawns a replacement."""

from __future__ import annotations

from aim_trainer.core.scoring import Difficulty, ShotRecord
from aim_trainer.core.spawner import Spawner
from aim_trainer.modes.base import BaseClickMode


class FlickMode(BaseClickMode):
    """Trains 3D target switching speed with 3 simultaneous spheres."""

    mode_name = "flick"
    target_count = 3

    def __init__(self, difficulty: Difficulty, spawner: Spawner) -> None:
        super().__init__(difficulty, spawner)
        self._last_hit_at: float = 0.0

    def start(self, now: float) -> None:
        self._reset_stats()
        self._last_hit_at = now
        for _ in range(self.target_count):
            self.targets.append(
                self.spawner.spawn(self.config.radius, now, existing=self.targets)
            )

    def update(
        self,
        dt: float,
        now: float,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        held: bool,
    ) -> None:
        pass

    def click(
        self,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        now: float,
    ) -> ShotRecord | None:
        hit_target = self._pop_hit_target(ray_origin, ray_dir)
        if hit_target is None:
            return self._record_miss(ray_origin, ray_dir, now)

        time_since_prev = max(0.0, now - self._last_hit_at)
        self._last_hit_at = now
        record = self._record_hit(hit_target, ray_origin, ray_dir, now, time_since_prev)
        self.targets.append(
            self.spawner.spawn(self.config.radius, now, existing=self.targets)
        )
        return record
