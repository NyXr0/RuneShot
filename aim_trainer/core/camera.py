"""3D FPS camera with yaw/pitch mouse look and perspective projection."""

from __future__ import annotations

import math
from dataclasses import dataclass

# Valorant's yaw/pitch degree increment per mouse count at sens=1.0 is 0.07 deg.
DEG_PER_PX_AT_SENS_1 = 0.07
MAX_PITCH_RAD = math.radians(85.0)


@dataclass
class Camera:
    """First-person camera fixed at the origin, rotating via yaw and pitch."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    yaw_rad: float = 0.0
    pitch_rad: float = 0.0
    fov_deg: float = 103.0
    sensitivity: float = 0.5

    @property
    def origin(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)

    def reset_orientation(self) -> None:
        self.yaw_rad = 0.0
        self.pitch_rad = 0.0

    def rotate(self, dx: float, dy: float) -> None:
        """Rotate camera from relative mouse movement (pixels)."""
        scale = math.radians(DEG_PER_PX_AT_SENS_1 * self.sensitivity)
        self.yaw_rad += dx * scale
        self.pitch_rad = max(
            -MAX_PITCH_RAD,
            min(MAX_PITCH_RAD, self.pitch_rad - dy * scale),
        )

    def forward(self) -> tuple[float, float, float]:
        """Unit vector pointing straight through the center crosshair."""
        cp = math.cos(self.pitch_rad)
        return (
            cp * math.sin(self.yaw_rad),
            math.sin(self.pitch_rad),
            cp * math.cos(self.yaw_rad),
        )

    def basis(
        self,
    ) -> tuple[
        tuple[float, float, float],
        tuple[float, float, float],
        tuple[float, float, float],
    ]:
        """Return orthonormal (right, up, forward) camera basis vectors."""
        sy = math.sin(self.yaw_rad)
        cy = math.cos(self.yaw_rad)
        sp = math.sin(self.pitch_rad)
        cp = math.cos(self.pitch_rad)

        right = (cy, 0.0, -sy)
        up = (-sp * sy, cp, -sp * cy)
        fwd = (cp * sy, sp, cp * cy)
        return right, up, fwd

    def world_to_camera(
        self, px: float, py: float, pz: float
    ) -> tuple[float, float, float]:
        """Transform world point (px, py, pz) into camera space (xc, yc, zc)."""
        dx = px - self.x
        dy = py - self.y
        dz = pz - self.z
        right, up, fwd = self.basis()
        xc = dx * right[0] + dy * right[1] + dz * right[2]
        yc = dx * up[0] + dy * up[1] + dz * up[2]
        zc = dx * fwd[0] + dy * fwd[1] + dz * fwd[2]
        return (xc, yc, zc)

    def focal_length(self, width: int) -> float:
        """Horizontal pinhole focal length in pixels."""
        return (width * 0.5) / math.tan(math.radians(self.fov_deg) * 0.5)

    def project(
        self, px: float, py: float, pz: float, width: int, height: int
    ) -> tuple[float, float, float] | None:
        """Project world point to screen (sx, sy, depth), or None if behind near plane."""
        xc, yc, zc = self.world_to_camera(px, py, pz)
        if zc <= 0.1:
            return None
        f = self.focal_length(width)
        sx = (width * 0.5) + (xc / zc) * f
        sy = (height * 0.5) - (yc / zc) * f
        return (sx, sy, zc)
