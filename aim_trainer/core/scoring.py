"""3D ray-sphere hit detection, difficulty parameters, and scoring rules."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum

from aim_trainer.core.target import Target


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass(frozen=True)
class DifficultyConfig:
    """Data-driven parameters for a difficulty level in 3D range units (meters)."""

    name: str
    radius: float
    reflex_lifetime: float
    tracking_speed: float


DIFFICULTIES: dict[Difficulty, DifficultyConfig] = {
    Difficulty.EASY: DifficultyConfig(
        name="Easy",
        radius=0.55,
        reflex_lifetime=1.5,
        tracking_speed=2.6,
    ),
    Difficulty.MEDIUM: DifficultyConfig(
        name="Medium",
        radius=0.38,
        reflex_lifetime=1.0,
        tracking_speed=4.2,
    ),
    Difficulty.HARD: DifficultyConfig(
        name="Hard",
        radius=0.24,
        reflex_lifetime=0.7,
        tracking_speed=6.5,
    ),
}


@dataclass(frozen=True)
class ShotRecord:
    """Single shot event recorded during a round."""

    t_ms: int
    x: int
    y: int
    hit: bool
    offset_px: float
    reaction_ms: int | None = None


@dataclass(frozen=True)
class SessionResult:
    """Summary of a completed (or ended) round."""

    mode: str
    difficulty: str
    duration_s: float
    score: int
    hits: int
    clicks: int
    accuracy: float
    mean_time_ms: float | None
    mean_offset_deg: float | None = None
    tracking_pct: float | None = None
    shots: list[ShotRecord] = field(default_factory=list)
    started_at: str = ""


def ray_hit_distance(
    origin: tuple[float, float, float],
    direction: tuple[float, float, float],
    target: Target,
) -> float | None:
    """Return distance along unit ray to sphere surface, or None on miss."""
    ocx = target.x - origin[0]
    ocy = target.y - origin[1]
    ocz = target.z - origin[2]

    t_ca = ocx * direction[0] + ocy * direction[1] + ocz * direction[2]
    if t_ca < 0.0:
        return None

    oc_len_sq = ocx * ocx + ocy * ocy + ocz * ocz
    d_sq = oc_len_sq - t_ca * t_ca
    r_sq = target.radius * target.radius
    if d_sq > r_sq:
        return None

    t_hc = math.sqrt(max(0.0, r_sq - d_sq))
    t_hit = t_ca - t_hc
    return t_hit if t_hit >= 0.0 else t_ca + t_hc


def is_ray_hit(
    origin: tuple[float, float, float],
    direction: tuple[float, float, float],
    target: Target,
) -> bool:
    """Return True if the crosshair ray intersects the 3D target sphere."""
    return ray_hit_distance(origin, direction, target) is not None


def angular_offset_deg(
    origin: tuple[float, float, float],
    direction: tuple[float, float, float],
    target: Target,
) -> float:
    """Angular distance in degrees between the crosshair ray and target center."""
    vx = target.x - origin[0]
    vy = target.y - origin[1]
    vz = target.z - origin[2]
    dist = math.sqrt(vx * vx + vy * vy + vz * vz)
    if dist <= 1e-9:
        return 0.0
    cos_theta = (vx * direction[0] + vy * direction[1] + vz * direction[2]) / dist
    cos_theta = max(-1.0, min(1.0, cos_theta))
    return math.degrees(math.acos(cos_theta))


def compute_accuracy(hits: int, clicks: int) -> float:
    """Return hits / clicks, or 0.0 when no clicks were made."""
    if clicks <= 0:
        return 0.0
    return hits / clicks


def hit_score(reaction_s: float) -> int:
    """100 base points plus up to 100 speed bonus, falling linearly to 0 at 1s."""
    bonus_ratio = max(0.0, min(1.0, 1.0 - max(0.0, reaction_s)))
    return 100 + round(100 * bonus_ratio)


def apply_miss_penalty(score: int) -> int:
    """Subtract 50 points for a miss or early click, clamped at 0."""
    return max(0, score - 50)


def tracking_score(time_on_target_s: float, round_length_s: float) -> int:
    """Percentage of round time held on target, clamped to [0, 100]."""
    if round_length_s <= 0:
        return 0
    pct = (time_on_target_s / round_length_s) * 100.0
    return max(0, min(100, round(pct)))
