"""3D Target data model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Target:
    """A 3D spherical target in range world coordinates (meters)."""

    x: float
    y: float
    z: float
    radius: float
    born_at: float
    lifetime: float | None = None
    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0

    def is_expired(self, now: float) -> bool:
        """Return True if the target has a lifetime and has expired by `now`."""
        if self.lifetime is None:
            return False
        return (now - self.born_at) >= self.lifetime
