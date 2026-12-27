"""3D open-air concrete shooting range and orange sphere renderer."""

from __future__ import annotations

import pygame

from aim_trainer.core.camera import Camera
from aim_trainer.core.target import Target
from aim_trainer.ui.theme import SCREEN_HEIGHT, SCREEN_WIDTH, Theme

ROOM_MIN_X = -8.0
ROOM_MAX_X = 8.0
ROOM_FLOOR_Y = -1.8
ROOM_WALL_TOP_Y = 4.2
ROOM_NEAR_Z = -4.0
ROOM_FAR_Z = 15.5

SKY_TOP = (72, 126, 198)
SKY_HORIZON = (158, 196, 232)

FLOOR_SUN = (162, 166, 168)
FLOOR_SHADOW = (96, 102, 108)
WALL_BACK_SUN = (152, 156, 158)
WALL_RIGHT_SUN = (170, 174, 176)
WALL_LEFT_SHADE = (88, 92, 98)
TILE_LINE_SUN = (118, 122, 126)
TILE_LINE_SHADE = (66, 70, 76)

ORANGE_DARK = (168, 62, 8)
ORANGE_MID = (238, 106, 20)
ORANGE_LIGHT = (255, 168, 72)

GREEN_DARK = (12, 118, 76)
GREEN_MID = (16, 185, 129)
GREEN_LIGHT = (110, 231, 183)


def _clip_poly_near(
    pts: list[tuple[float, float, float]], near_z: float = 0.15
) -> list[tuple[float, float, float]]:
    if not pts:
        return []
    out: list[tuple[float, float, float]] = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        a_in = a[2] >= near_z
        b_in = b[2] >= near_z
        if a_in and b_in:
            out.append(b)
        elif a_in and not b_in:
            t = (near_z - a[2]) / (b[2] - a[2])
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), near_z))
        elif not a_in and b_in:
            t = (near_z - a[2]) / (b[2] - a[2])
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), near_z))
            out.append(b)
    return out


def _draw_poly_3d(
    surface: pygame.Surface,
    camera: Camera,
    world_pts: list[tuple[float, float, float]],
    color: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
) -> None:
    cam_pts = [camera.world_to_camera(*p) for p in world_pts]
    clipped = _clip_poly_near(cam_pts)
    if len(clipped) < 3:
        return
    f = camera.focal_length(SCREEN_WIDTH)
    screen_pts = [
        (
            (SCREEN_WIDTH * 0.5) + (p[0] / p[2]) * f,
            (SCREEN_HEIGHT * 0.5) - (p[1] / p[2]) * f,
        )
        for p in clipped
    ]
    pygame.draw.polygon(surface, color, screen_pts)
    if outline is not None:
        pygame.draw.polygon(surface, outline, screen_pts, width=1)


def _draw_line_3d(
    surface: pygame.Surface,
    camera: Camera,
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    color: tuple[int, int, int],
    width: int = 1,
    near_z: float = 0.15,
) -> None:
    c1 = camera.world_to_camera(*p1)
    c2 = camera.world_to_camera(*p2)
    if c1[2] < near_z and c2[2] < near_z:
        return
    if c1[2] < near_z:
        t = (near_z - c1[2]) / (c2[2] - c1[2])
        c1 = (c1[0] + t * (c2[0] - c1[0]), c1[1] + t * (c2[1] - c1[1]), near_z)
    elif c2[2] < near_z:
        t = (near_z - c2[2]) / (c1[2] - c2[2])
        c2 = (c2[0] + t * (c1[0] - c2[0]), c2[1] + t * (c1[1] - c2[1]), near_z)

    f = camera.focal_length(SCREEN_WIDTH)
    sx1 = (SCREEN_WIDTH * 0.5) + (c1[0] / c1[2]) * f
    sy1 = (SCREEN_HEIGHT * 0.5) - (c1[1] / c1[2]) * f
    sx2 = (SCREEN_WIDTH * 0.5) + (c2[0] / c2[2]) * f
    sy2 = (SCREEN_HEIGHT * 0.5) - (c2[1] / c2[2]) * f
    pygame.draw.line(surface, color, (sx1, sy1), (sx2, sy2), width)


def _draw_box_3d(
    surface: pygame.Surface,
    camera: Camera,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    top_col: tuple[int, int, int],
    front_col: tuple[int, int, int],
    side_col: tuple[int, int, int],
    grid_col: tuple[int, int, int],
) -> None:
    if camera.y > y1:
        _draw_poly_3d(
            surface,
            camera,
            [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            top_col,
            outline=grid_col,
        )
    if camera.z < z0:
        _draw_poly_3d(
            surface,
            camera,
            [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
            front_col,
            outline=grid_col,
        )
    if x1 < camera.x:
        _draw_poly_3d(
            surface,
            camera,
            [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
            side_col,
            outline=grid_col,
        )
    if x0 > camera.x:
        _draw_poly_3d(
            surface,
            camera,
            [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            side_col,
            outline=grid_col,
        )


def _draw_sky(surface: pygame.Surface, camera: Camera) -> None:
    bands = 24
    band_h = SCREEN_HEIGHT // bands + 1
    for i in range(bands):
        t = i / (bands - 1)
        col = (
            int(SKY_TOP[0] + t * (SKY_HORIZON[0] - SKY_TOP[0])),
            int(SKY_TOP[1] + t * (SKY_HORIZON[1] - SKY_TOP[1])),
            int(SKY_TOP[2] + t * (SKY_HORIZON[2] - SKY_TOP[2])),
        )
        pygame.draw.rect(surface, col, pygame.Rect(0, i * band_h, SCREEN_WIDTH, band_h))

    yaw_px = -camera.yaw_rad * 420.0
    pitch_px = camera.pitch_rad * 320.0
    clouds = [
        (220, 120, 210, 38),
        (560, 95, 260, 44),
        (980, 130, 240, 40),
        (1240, 110, 180, 34),
    ]
    for cx, cy, cw, ch in clouds:
        sx = (cx + yaw_px) % (SCREEN_WIDTH + 300) - 150
        sy = cy + pitch_px
        if -100 < sy < SCREEN_HEIGHT * 0.65:
            cloud_surf = pygame.Surface((cw, ch), pygame.SRCALPHA)
            pygame.draw.ellipse(cloud_surf, (235, 245, 255, 65), (0, 6, cw, ch - 6))
            pygame.draw.ellipse(cloud_surf, (245, 250, 255, 80), (cw // 4, 0, cw // 2, ch))
            surface.blit(cloud_surf, (sx, sy))


def draw_range_environment(surface: pygame.Surface, camera: Camera) -> None:
    _draw_sky(surface, camera)

    _draw_poly_3d(
        surface,
        camera,
        [
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (ROOM_MAX_X, ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (ROOM_MAX_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
        ],
        FLOOR_SUN,
    )
    _draw_poly_3d(
        surface,
        camera,
        [
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (-0.5, ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (-3.8, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
        ],
        FLOOR_SHADOW,
    )

    for x in range(-8, 9, 1):
        _draw_line_3d(
            surface,
            camera,
            (float(x), ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (float(x), ROOM_FLOOR_Y, ROOM_FAR_Z),
            TILE_LINE_SUN,
        )
    for z in range(-4, 16, 1):
        _draw_line_3d(
            surface,
            camera,
            (ROOM_MIN_X, ROOM_FLOOR_Y, float(z)),
            (ROOM_MAX_X, ROOM_FLOOR_Y, float(z)),
            TILE_LINE_SUN,
        )

    _draw_poly_3d(
        surface,
        camera,
        [
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MAX_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MAX_X, ROOM_WALL_TOP_Y, ROOM_FAR_Z),
            (ROOM_MIN_X, ROOM_WALL_TOP_Y, ROOM_FAR_Z),
        ],
        WALL_BACK_SUN,
    )
    _draw_poly_3d(
        surface,
        camera,
        [
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (-3.8, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MIN_X, ROOM_WALL_TOP_Y, ROOM_FAR_Z),
        ],
        WALL_LEFT_SHADE,
    )
    for x in range(-8, 9, 1):
        _draw_line_3d(
            surface,
            camera,
            (float(x), ROOM_FLOOR_Y, ROOM_FAR_Z),
            (float(x), ROOM_WALL_TOP_Y, ROOM_FAR_Z),
            TILE_LINE_SUN,
        )
    for y in (-1.0, 0.0, 1.0, 2.0, 3.0, 4.0):
        _draw_line_3d(
            surface,
            camera,
            (ROOM_MIN_X, y, ROOM_FAR_Z),
            (ROOM_MAX_X, y, ROOM_FAR_Z),
            TILE_LINE_SUN,
        )

    _draw_poly_3d(
        surface,
        camera,
        [
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (ROOM_MIN_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MIN_X, ROOM_WALL_TOP_Y, ROOM_FAR_Z),
            (ROOM_MIN_X, ROOM_WALL_TOP_Y, ROOM_NEAR_Z),
        ],
        WALL_LEFT_SHADE,
    )
    for z in range(-4, 16, 1):
        _draw_line_3d(
            surface,
            camera,
            (ROOM_MIN_X, ROOM_FLOOR_Y, float(z)),
            (ROOM_MIN_X, ROOM_WALL_TOP_Y, float(z)),
            TILE_LINE_SHADE,
        )
    for y in (-1.0, 0.0, 1.0, 2.0, 3.0, 4.0):
        _draw_line_3d(
            surface,
            camera,
            (ROOM_MIN_X, y, ROOM_NEAR_Z),
            (ROOM_MIN_X, y, ROOM_FAR_Z),
            TILE_LINE_SHADE,
        )

    _draw_poly_3d(
        surface,
        camera,
        [
            (ROOM_MAX_X, ROOM_FLOOR_Y, ROOM_NEAR_Z),
            (ROOM_MAX_X, ROOM_FLOOR_Y, ROOM_FAR_Z),
            (ROOM_MAX_X, ROOM_WALL_TOP_Y, ROOM_FAR_Z),
            (ROOM_MAX_X, ROOM_WALL_TOP_Y, ROOM_NEAR_Z),
        ],
        WALL_RIGHT_SUN,
    )
    for z in range(-4, 16, 1):
        _draw_line_3d(
            surface,
            camera,
            (ROOM_MAX_X, ROOM_FLOOR_Y, float(z)),
            (ROOM_MAX_X, ROOM_WALL_TOP_Y, float(z)),
            TILE_LINE_SUN,
        )
    for y in (-1.0, 0.0, 1.0, 2.0, 3.0, 4.0):
        _draw_line_3d(
            surface,
            camera,
            (ROOM_MAX_X, y, ROOM_NEAR_Z),
            (ROOM_MAX_X, y, ROOM_FAR_Z),
            TILE_LINE_SUN,
        )

    _draw_box_3d(
        surface, camera, -7.8, -4.8, ROOM_FLOOR_Y, 0.2, 13.2, 15.4,
        (96, 100, 106), (78, 82, 88), (70, 74, 80), TILE_LINE_SHADE,
    )
    _draw_box_3d(
        surface, camera, 1.8, 7.8, ROOM_FLOOR_Y, -0.4, 12.5, 15.4,
        (178, 182, 184), (148, 152, 156), (132, 136, 140), TILE_LINE_SUN,
    )
    _draw_box_3d(
        surface, camera, 4.6, 6.4, -0.4, 1.0, 13.2, 15.0,
        (182, 186, 188), (152, 156, 160), (134, 138, 142), TILE_LINE_SUN,
    )
    _draw_box_3d(
        surface, camera, -5.8, -2.4, ROOM_FLOOR_Y, -0.4, 7.2, 10.2,
        (174, 178, 180), (132, 136, 142), (154, 158, 162), TILE_LINE_SUN,
    )


def draw_targets_3d(
    surface: pygame.Surface,
    theme: Theme,
    camera: Camera,
    targets: list[Target],
    is_tracking: bool = False,
    tracking_on_target: bool = False,
) -> None:
    f = camera.focal_length(SCREEN_WIDTH)
    projected: list[tuple[float, float, float, float]] = []

    for t in targets:
        shadow_proj = camera.project(t.x, ROOM_FLOOR_Y, t.z, SCREEN_WIDTH, SCREEN_HEIGHT)
        if shadow_proj is not None:
            shx, shy, shz = shadow_proj
            sh_rx = max(4, int((t.radius / shz) * f * 0.9))
            sh_ry = max(2, int(sh_rx * 0.28))
            if -sh_rx <= shx <= SCREEN_WIDTH + sh_rx and -sh_ry <= shy <= SCREEN_HEIGHT + sh_ry:
                pygame.draw.ellipse(
                    surface,
                    (74, 78, 84),
                    pygame.Rect(int(shx - sh_rx), int(shy - sh_ry), sh_rx * 2, sh_ry * 2),
                )

        proj = camera.project(t.x, t.y, t.z, SCREEN_WIDTH, SCREEN_HEIGHT)
        if proj is None:
            continue
        sx, sy, zc = proj
        r_px = (t.radius / zc) * f
        if r_px < 2.0:
            continue
        if sx + r_px < 0 or sx - r_px > SCREEN_WIDTH or sy + r_px < 0 or sy - r_px > SCREEN_HEIGHT:
            continue
        projected.append((zc, sx, sy, r_px))

    projected.sort(key=lambda item: item[0], reverse=True)

    if is_tracking and tracking_on_target:
        dark, mid, light = GREEN_DARK, GREEN_MID, GREEN_LIGHT
    else:
        dark, mid, light = ORANGE_DARK, ORANGE_MID, ORANGE_LIGHT

    for _zc, sx, sy, r_px in projected:
        r_int = max(4, round(r_px))
        cx, cy = round(sx), round(sy)

        pygame.draw.circle(surface, dark, (cx, cy), r_int)
        mid_r = max(2, int(r_int * 0.88))
        pygame.draw.circle(surface, mid, (cx - int(r_int * 0.08), cy - int(r_int * 0.08)), mid_r)
        hi_r = max(2, int(r_int * 0.42))
        pygame.draw.circle(surface, light, (cx - int(r_int * 0.26), cy - int(r_int * 0.28)), hi_r)
