"""3D Tracking mode: hold left-click while keeping center crosshair on moving sphere."""

from __future__ import annotations

import math

from aim_trainer.core.scoring import (
    DIFFICULTIES,
    Difficulty,
    SessionResult,
    ShotRecord,
    angular_offset_deg,
    is_ray_hit,
    tracking_score,
)
from aim_trainer.core.spawner import Spawner
from aim_trainer.core.target import Target


class TrackingMode:
    """Trains smooth 3D camera tracking over a moving sphere."""

    mode_name = "tracking"

    def __init__(self, difficulty: Difficulty, spawner: Spawner) -> None:
        self.difficulty = difficulty
        self.config = DIFFICULTIES[difficulty]
        self.spawner = spawner
        self.targets: list[Target] = []
        self.time_on_target_s: float = 0.0
        self.total_time_s: float = 0.0
        self.is_on_target: bool = False
        self.clicks: int = 0
        self.hits: int = 0

    def start(self, now: float) -> None:
        self.targets.clear()
        self.time_on_target_s = 0.0
        self.total_time_s = 0.0
        self.is_on_target = False
        self.clicks = 0
        self.hits = 0

        theta = self.spawner.rng.uniform(0.0, 2.0 * math.pi)
        phi = self.spawner.rng.uniform(-0.35, 0.35)
        speed = self.config.tracking_speed
        vx = math.cos(phi) * math.cos(theta) * speed
        vy = math.sin(phi) * speed
        vz = math.cos(phi) * math.sin(theta) * speed * 0.5
        self.targets.append(
            self.spawner.spawn(self.config.radius, now, vx=vx, vy=vy, vz=vz)
        )

    def update(
        self,
        dt: float,
        now: float,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        held: bool,
    ) -> None:
        if not self.targets or dt <= 0.0:
            self.is_on_target = False
            return

        target = self.targets[0]
        target.x += target.vx * dt
        target.y += target.vy * dt
        target.z += target.vz * dt

        b = self.spawner.bounds
        r = target.radius
        if target.x <= b.min_x + r:
            target.x = b.min_x + r
            target.vx = abs(target.vx)
        elif target.x >= b.max_x - r:
            target.x = b.max_x - r
            target.vx = -abs(target.vx)

        if target.y <= b.min_y + r:
            target.y = b.min_y + r
            target.vy = abs(target.vy)
        elif target.y >= b.max_y - r:
            target.y = b.max_y - r
            target.vy = -abs(target.vy)

        if target.z <= b.min_z + r:
            target.z = b.min_z + r
            target.vz = abs(target.vz)
        elif target.z >= b.max_z - r:
            target.z = b.max_z - r
            target.vz = -abs(target.vz)

        self.total_time_s += dt
        self.is_on_target = held and is_ray_hit(ray_origin, ray_dir, target)
        if self.is_on_target:
            self.time_on_target_s += dt

    def click(
        self,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        now: float,
    ) -> ShotRecord | None:
        if not self.targets:
            return None
        target = self.targets[0]
        hit = is_ray_hit(ray_origin, ray_dir, target)
        self.clicks += 1
        if hit:
            self.hits += 1
        return ShotRecord(
            t_ms=round(now * 1000),
            x=0,
            y=0,
            hit=hit,
            offset_px=round(angular_offset_deg(ray_origin, ray_dir, target), 3),
            reaction_ms=None,
        )

    def result(self, now: float) -> SessionResult:
        round_len = max(now, self.total_time_s)
        pct = (self.time_on_target_s / round_len * 100.0) if round_len > 0 else 0.0
        score = tracking_score(self.time_on_target_s, round_len)
        return SessionResult(
            mode=self.mode_name,
            difficulty=self.difficulty.value,
            duration_s=round_len,
            score=score,
            hits=self.hits,
            clicks=self.clicks,
            accuracy=pct / 100.0,
            mean_time_ms=None,
            mean_offset_deg=None,
            tracking_pct=round(pct, 1),
        )
