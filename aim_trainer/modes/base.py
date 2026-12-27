"""GameMode protocol and shared 3D ray-cast click-mode helpers."""

from __future__ import annotations

from typing import Protocol

from aim_trainer.core.scoring import (
    DIFFICULTIES,
    Difficulty,
    SessionResult,
    ShotRecord,
    angular_offset_deg,
    apply_miss_penalty,
    compute_accuracy,
    hit_score,
    ray_hit_distance,
)
from aim_trainer.core.spawner import Spawner
from aim_trainer.core.target import Target


class GameMode(Protocol):
    """Interface implemented by every 3D aim-trainer game mode."""

    targets: list[Target]

    def start(self, now: float) -> None: ...
    def update(
        self,
        dt: float,
        now: float,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        held: bool,
    ) -> None: ...
    def click(
        self,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        now: float,
    ) -> ShotRecord | None: ...
    def result(self, now: float) -> SessionResult: ...


class BaseClickMode:
    """Shared state and 3D ray-sphere hit/miss logic for click-based modes."""

    mode_name: str = ""

    def __init__(self, difficulty: Difficulty, spawner: Spawner) -> None:
        self.difficulty = difficulty
        self.config = DIFFICULTIES[difficulty]
        self.spawner = spawner
        self.targets: list[Target] = []
        self.score: int = 0
        self.hits: int = 0
        self.clicks: int = 0
        self.reaction_times_ms: list[int] = []
        self.offsets_deg: list[float] = []

    def _reset_stats(self) -> None:
        self.targets.clear()
        self.score = 0
        self.hits = 0
        self.clicks = 0
        self.reaction_times_ms.clear()
        self.offsets_deg.clear()

    def _pop_hit_target(
        self,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
    ) -> Target | None:
        """Pick the closest hit target along the crosshair ray (newest on tie)."""
        best_idx: int | None = None
        best_dist = float("inf")
        for idx in range(len(self.targets) - 1, -1, -1):
            dist = ray_hit_distance(ray_origin, ray_dir, self.targets[idx])
            if dist is not None and dist < best_dist - 1e-6:
                best_dist = dist
                best_idx = idx
        if best_idx is None:
            return None
        return self.targets.pop(best_idx)

    def _record_hit(
        self,
        target: Target,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        now: float,
        reaction_s: float,
    ) -> ShotRecord:
        self.clicks += 1
        self.hits += 1
        offset = angular_offset_deg(ray_origin, ray_dir, target)
        reaction_ms = max(0, round(reaction_s * 1000))
        self.score += hit_score(reaction_s)
        self.reaction_times_ms.append(reaction_ms)
        self.offsets_deg.append(offset)
        return ShotRecord(
            t_ms=round(now * 1000),
            x=0,
            y=0,
            hit=True,
            offset_px=round(offset, 3),
            reaction_ms=reaction_ms,
        )

    def _record_miss(
        self,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        now: float,
    ) -> ShotRecord:
        self.clicks += 1
        self.score = apply_miss_penalty(self.score)
        offset = (
            min(angular_offset_deg(ray_origin, ray_dir, t) for t in self.targets)
            if self.targets
            else 0.0
        )
        return ShotRecord(
            t_ms=round(now * 1000),
            x=0,
            y=0,
            hit=False,
            offset_px=round(offset, 3),
            reaction_ms=None,
        )

    def result(self, now: float) -> SessionResult:
        mean_time = (
            sum(self.reaction_times_ms) / len(self.reaction_times_ms)
            if self.reaction_times_ms
            else None
        )
        mean_offset = (
            sum(self.offsets_deg) / len(self.offsets_deg)
            if self.offsets_deg
            else None
        )
        return SessionResult(
            mode=self.mode_name,
            difficulty=self.difficulty.value,
            duration_s=now,
            score=self.score,
            hits=self.hits,
            clicks=self.clicks,
            accuracy=compute_accuracy(self.hits, self.clicks),
            mean_time_ms=round(mean_time, 1) if mean_time is not None else None,
            mean_offset_deg=round(mean_offset, 2) if mean_offset is not None else None,
        )
