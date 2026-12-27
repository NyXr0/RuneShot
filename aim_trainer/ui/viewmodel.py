"""3D AK-47 viewmodel rendered from the extracted ak47_low.json mesh."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pygame

from aim_trainer.ui.theme import SCREEN_HEIGHT, SCREEN_WIDTH

_ASSET_PATH = Path(__file__).resolve().parent.parent / "assets" / "ak47_low.json"


def _sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l <= 1e-9:
        return (0.0, 0.0, 1.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _region_color(cx: float, cy: float, cz: float) -> tuple[int, int, int]:
    """Assign walnut wood vs gunmetal steel base color by AK-47 anatomy (-X is barrel)."""
    if cx > 0.24:
        return (150, 74, 34)
    if 0.06 < cx < 0.20 and cz < -0.02:
        return (142, 68, 30)
    if -0.27 < cx < -0.04 and cz > -0.02:
        return (156, 78, 36)
    return (54, 58, 66)


class RifleViewmodel:
    """First-person 3D AK-47 viewmodel with recoil, muzzle flash, and sway."""

    def __init__(self) -> None:
        self.recoil = 0.0
        self.muzzle_flash_s = 0.0
        self.sway_x = 0.0
        self.sway_y = 0.0
        self._muzzle_px = (180, 130)
        self._sprite = self._render_3d_ak47()

    def _render_3d_ak47(self) -> pygame.Surface:
        w, h = 760, 460
        hi = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)

        if not _ASSET_PATH.exists():
            return pygame.transform.smoothscale(hi, (w, h))

        data = json.loads(_ASSET_PATH.read_text(encoding="utf-8"))
        raw_verts = data["verts"]
        tris = data["tris"]

        yaw = math.radians(-22.0)
        pitch = math.radians(6.0)
        roll = math.radians(-4.0)

        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)

        cam_verts: list[tuple[float, float, float]] = []
        for vx, vy, vz in raw_verts:
            x0, y0, z0 = vy, vz, -vx
            x1 = x0 * cr - y0 * sr
            y1 = x0 * sr + y0 * cr
            z1 = z0
            x2 = x1
            y2 = y1 * cp - z1 * sp
            z2 = y1 * sp + z1 * cp
            x3 = x2 * cy + z2 * sy
            y3 = y2
            z3 = -x2 * sy + z2 * cy
            cam_verts.append((x3 + 0.20, y3 - 0.14, z3 + 0.56))

        light_dir = _norm((0.55, 0.75, -0.35))
        f = 1350.0
        cx_scr, cy_scr = w, h

        render_tris: list[tuple[float, list[tuple[float, float]], tuple[int, int, int]]] = []
        for i0, i1, i2, _mat in tris:
            p0, p1, p2 = cam_verts[i0], cam_verts[i1], cam_verts[i2]
            if p0[2] <= 0.08 or p1[2] <= 0.08 or p2[2] <= 0.08:
                continue

            normal = _norm(_cross(_sub(p1, p0), _sub(p2, p0)))
            center = (
                (p0[0] + p1[0] + p2[0]) / 3.0,
                (p0[1] + p1[1] + p2[1]) / 3.0,
                (p0[2] + p1[2] + p2[2]) / 3.0,
            )
            if _dot(normal, center) > 0.0:
                normal = (-normal[0], -normal[1], -normal[2])

            rv0, rv1, rv2 = raw_verts[i0], raw_verts[i1], raw_verts[i2]
            base_r, base_g, base_b = _region_color(
                (rv0[0] + rv1[0] + rv2[0]) / 3.0,
                (rv0[1] + rv1[1] + rv2[1]) / 3.0,
                (rv0[2] + rv1[2] + rv2[2]) / 3.0,
            )

            ndotl = max(0.0, _dot(normal, light_dir))
            view_dir = _norm((-center[0], -center[1], -center[2]))
            half_v = _norm((light_dir[0] + view_dir[0], light_dir[1] + view_dir[1], light_dir[2] + view_dir[2]))
            spec = pow(max(0.0, _dot(normal, half_v)), 24.0) * (42 if base_r < 80 else 18)

            shade = 0.32 + 0.68 * ndotl
            col = (
                max(0, min(255, int(base_r * shade + spec))),
                max(0, min(255, int(base_g * shade + spec))),
                max(0, min(255, int(base_b * shade + spec))),
            )

            pts2d = [(cx_scr + (p[0] / p[2]) * f, cy_scr - (p[1] / p[2]) * f) for p in (p0, p1, p2)]
            render_tris.append(((p0[2] + p1[2] + p2[2]) / 3.0, pts2d, col))

        render_tris.sort(key=lambda item: item[0], reverse=True)
        for _d, pts2d, col in render_tris:
            pygame.draw.polygon(hi, col, pts2d)

        tip_idx = min(range(len(raw_verts)), key=lambda i: raw_verts[i][0])
        tp = cam_verts[tip_idx]
        if tp[2] > 0.1:
            self._muzzle_px = (
                int((cx_scr + (tp[0] / tp[2]) * f) * 0.5),
                int((cy_scr - (tp[1] / tp[2]) * f) * 0.5),
            )

        return pygame.transform.smoothscale(hi, (w, h))

    def trigger_fire(self) -> None:
        self.recoil = 1.0
        self.muzzle_flash_s = 0.045

    def add_sway(self, dx: float, dy: float) -> None:
        self.sway_x = max(-18.0, min(18.0, self.sway_x - dx * 0.14))
        self.sway_y = max(-14.0, min(14.0, self.sway_y - dy * 0.14))

    def update(self, dt: float) -> None:
        if self.recoil > 0.0:
            self.recoil = max(0.0, self.recoil - dt * 8.5)
        if self.muzzle_flash_s > 0.0:
            self.muzzle_flash_s = max(0.0, self.muzzle_flash_s - dt)
        decay = min(1.0, dt * 10.0)
        self.sway_x *= 1.0 - decay
        self.sway_y *= 1.0 - decay

    def draw(self, surface: pygame.Surface) -> None:
        kick_x = self.recoil * 16.0
        kick_y = self.recoil * 22.0
        x = SCREEN_WIDTH - self._sprite.get_width() + round(self.sway_x + kick_x) + 30
        y = SCREEN_HEIGHT - self._sprite.get_height() + round(self.sway_y + kick_y) + 30

        if self.muzzle_flash_s > 0.0:
            fx = x + self._muzzle_px[0]
            fy = y + self._muzzle_px[1]
            flash = pygame.Surface((90, 90), pygame.SRCALPHA)
            pygame.draw.circle(flash, (255, 195, 90, 125), (45, 45), 34)
            pygame.draw.circle(flash, (255, 245, 200, 215), (45, 45), 16)
            surface.blit(flash, (fx - 45, fy - 45))

        surface.blit(self._sprite, (x, y))
