"""3D Reflex mode: target appears after a random delay, then expires."""

from __future__ import annotations

from aim_trainer.core.scoring import Difficulty, ShotRecord
from aim_trainer.core.spawner import Spawner
from aim_trainer.modes.base import BaseClickMode


class ReflexMode(BaseClickMode):
    """Trains reaction time with delayed, expiring 3D targets."""

    mode_name = "reflex"

    def __init__(
        self,
        difficulty: Difficulty,
        spawner: Spawner,
        min_delay_s: float = 0.4,
        max_delay_s: float = 1.4,
    ) -> None:
        super().__init__(difficulty, spawner)
        self.min_delay_s = min_delay_s
        self.max_delay_s = max_delay_s
        self._next_spawn_at: float = 0.0

    def _schedule_next(self, now: float) -> None:
        delay = self.spawner.rng.uniform(self.min_delay_s, self.max_delay_s)
        self._next_spawn_at = now + delay

    def start(self, now: float) -> None:
        self._reset_stats()
        self._schedule_next(now)

    def update(
        self,
        dt: float,
        now: float,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        held: bool,
    ) -> None:
        if self.targets:
            if self.targets[0].is_expired(now):
                self.targets.clear()
                self._schedule_next(now)
        elif now >= self._next_spawn_at:
            self.targets.append(
                self.spawner.spawn(
                    self.config.radius,
                    now,
                    lifetime=self.config.reflex_lifetime,
                )
            )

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
        self._schedule_next(now)
        return record
