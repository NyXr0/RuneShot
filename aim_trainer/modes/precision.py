"""3D Precision mode: one half-radius target at a time."""

from __future__ import annotations

from aim_trainer.core.scoring import Difficulty, ShotRecord
from aim_trainer.core.spawner import Spawner
from aim_trainer.modes.base import BaseClickMode


class PrecisionMode(BaseClickMode):
    """Trains micro-adjustment accuracy with a single half-sized sphere."""

    mode_name = "precision"

    def __init__(self, difficulty: Difficulty, spawner: Spawner) -> None:
        super().__init__(difficulty, spawner)
        self.target_radius = self.config.radius * 0.5

    def start(self, now: float) -> None:
        self._reset_stats()
        self.targets.append(self.spawner.spawn(self.target_radius, now))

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

        reaction_s = max(0.0, now - hit_target.born_at)
        record = self._record_hit(hit_target, ray_origin, ray_dir, now, reaction_s)
        self.targets.append(self.spawner.spawn(self.target_radius, now))
        return record
