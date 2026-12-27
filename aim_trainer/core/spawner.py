"""3D target spawner inside a shooting-range volume."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from aim_trainer.core.target import Target


@dataclass(frozen=True)
class RangeBounds:
    """3D shooting-range box in front of the player at (0, 0, 0)."""

    min_x: float = -5.2
    max_x: float = 5.2
    min_y: float = -1.4
    max_y: float = 2.6
    min_z: float = 8.5
    max_z: float = 13.5


class Spawner:
    """Places 3D spherical targets inside RangeBounds without overlap."""

    def __init__(
        self,
        bounds: RangeBounds | None = None,
        rng: random.Random | None = None,
        padding: float = 0.35,
    ) -> None:
        self.bounds = bounds or RangeBounds()
        self.rng = rng or random.Random()
        self.padding = padding

    def spawn(
        self,
        radius: float,
        now: float,
        existing: list[Target] | None = None,
        lifetime: float | None = None,
        vx: float = 0.0,
        vy: float = 0.0,
        vz: float = 0.0,
        max_attempts: int = 80,
    ) -> Target:
        """Return a new 3D Target inside bounds, avoiding overlap with `existing`."""
        min_x = self.bounds.min_x + radius
        max_x = self.bounds.max_x - radius
        min_y = self.bounds.min_y + radius
        max_y = self.bounds.max_y - radius
        min_z = self.bounds.min_z + radius
        max_z = self.bounds.max_z - radius

        others = existing or []
        best_x = self.rng.uniform(min_x, max_x)
        best_y = self.rng.uniform(min_y, max_y)
        best_z = self.rng.uniform(min_z, max_z)
        best_clearance = -1e9

        for _ in range(max_attempts):
            cx = self.rng.uniform(min_x, max_x)
            cy = self.rng.uniform(min_y, max_y)
            cz = self.rng.uniform(min_z, max_z)
            if not others:
                best_x, best_y, best_z = cx, cy, cz
                break

            min_gap = min(
                math.sqrt((cx - o.x) ** 2 + (cy - o.y) ** 2 + (cz - o.z) ** 2)
                - (radius + o.radius + self.padding)
                for o in others
            )
            if min_gap >= 0.0:
                best_x, best_y, best_z = cx, cy, cz
                break
            if min_gap > best_clearance:
                best_clearance = min_gap
                best_x, best_y, best_z = cx, cy, cz

        return Target(
            x=best_x,
            y=best_y,
            z=best_z,
            radius=radius,
            born_at=now,
            lifetime=lifetime,
            vx=vx,
            vy=vy,
            vz=vz,
        )
