"""Reference-matched tactical HUD panels and center FPS crosshair."""

from __future__ import annotations

import pygame

from aim_trainer.ui.theme import (
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SUCCESS,
    TEXT_PRIMARY,
    Theme,
)

HUD_BG = (18, 28, 44, 215)
HUD_BORDER = (68, 92, 122)
HUD_MUTED = (165, 182, 204)
HUD_CYAN = (56, 189, 248)

TASK_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "flick": ("SIMPLE FLICK", "Kill the targets as fast as you can"),
    "precision": ("PRECISION", "Hit each small target cleanly"),
    "reflex": ("REFLEX", "React before the target expires"),
    "tracking": ("TRACKING", "Hold fire on the moving sphere"),
}


def _draw_hud_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    radius: int = 8,
) -> None:
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, HUD_BG, panel.get_rect(), border_radius=radius)
    pygame.draw.rect(panel, HUD_BORDER, panel.get_rect(), width=1, border_radius=radius)
    surface.blit(panel, rect.topleft)


def _format_hms(seconds: float) -> str:
    total = max(0, int(seconds))
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def _format_ms(seconds: float) -> str:
    total = max(0, int(seconds))
    m = total // 60
    s = total % 60
    return f"{m}:{s:02d}"


def draw_hud(
    surface: pygame.Surface,
    theme: Theme,
    mode_name: str,
    difficulty_name: str,
    remaining_s: float,
    elapsed_s: float,
    score: int,
    hits: int,
    clicks: int,
    accuracy: float,
    mean_time_ms: float | None = None,
    tracking_pct: float | None = None,
) -> None:
    """Draw the 5 tactical HUD widgets matching the reference layout."""
    # 1. Top-Left: SESSION card
    sess_rect = pygame.Rect(16, 16, 212, 134)
    _draw_hud_panel(surface, sess_rect)
    surface.blit(theme.text("SESSION", theme.font_small, HUD_MUTED), (26, 24))
    time_el = theme.text(_format_hms(elapsed_s), theme.font_small, TEXT_PRIMARY)
    surface.blit(time_el, time_el.get_rect(topright=(218, 24)))
    pygame.draw.line(surface, HUD_BORDER, (24, 46), (220, 46), 1)

    acc_pct = f"{accuracy * 100:.0f}%"
    avg_ttk = f"{mean_time_ms / 1000.0:.3f}s" if mean_time_ms is not None else "—"
    kps = f"{(hits / elapsed_s):.2f}" if elapsed_s > 0.2 else "0.00"
    rows = [
        ("Kill Count:", f"{hits}"),
        ("Accuracy:", acc_pct),
        ("Damage:", f"{hits}/{clicks} ({acc_pct})"),
        ("Avg TTK:", avg_ttk),
        ("KPS:", kps),
    ]
    ry = 52
    for lbl, val in rows:
        surface.blit(theme.text(lbl, theme.font_small, HUD_MUTED), (26, ry))
        vs = theme.text(val, theme.font_small, TEXT_PRIMARY)
        surface.blit(vs, vs.get_rect(topright=(218, ry)))
        ry += 18

    # 2. Top-Center: Angled PTS | TIMER | ACCURACY scoreboard
    cx = SCREEN_WIDTH // 2
    board = pygame.Surface((540, 62), pygame.SRCALPHA)
    # Left wing (PTS)
    pygame.draw.polygon(board, HUD_BG, [(0, 4), (190, 4), (200, 54), (18, 54)])
    pygame.draw.polygon(board, HUD_BORDER, [(0, 4), (190, 4), (200, 54), (18, 54)], width=1)
    # Center trapezoid (Timer)
    pygame.draw.polygon(board, (26, 39, 58, 230), [(196, 2), (344, 2), (334, 58), (206, 58)])
    pygame.draw.polygon(board, HUD_BORDER, [(196, 2), (344, 2), (334, 58), (206, 58)], width=1)
    # Right wing (ACCURACY)
    pygame.draw.polygon(board, HUD_BG, [(350, 4), (540, 4), (522, 54), (340, 54)])
    pygame.draw.polygon(board, HUD_BORDER, [(350, 4), (540, 4), (522, 54), (340, 54)], width=1)
    surface.blit(board, (cx - 270, 12))

    pts_lbl = theme.text("PTS", theme.font_small, HUD_MUTED)
    surface.blit(pts_lbl, pts_lbl.get_rect(center=(cx - 170, 27)))
    pts_val = theme.text(f"{score}", theme.font_heading, TEXT_PRIMARY)
    surface.blit(pts_val, pts_val.get_rect(center=(cx - 170, 49)))

    tm_str = _format_ms(remaining_s)
    tm_val = theme.text(tm_str, theme.font_heading, TEXT_PRIMARY)
    surface.blit(tm_val, tm_val.get_rect(center=(cx, 43)))

    acc_lbl = theme.text("ACCURACY" if tracking_pct is None else "ON TARGET", theme.font_small, HUD_MUTED)
    surface.blit(acc_lbl, acc_lbl.get_rect(center=(cx + 170, 27)))
    right_metric = acc_pct if tracking_pct is None else f"{tracking_pct:.0f}%"
    acc_val = theme.text(right_metric, theme.font_heading, TEXT_PRIMARY)
    surface.blit(acc_val, acc_val.get_rect(center=(cx + 170, 49)))

    # 3. Top-Right: CURRENT TASK card
    task_rect = pygame.Rect(SCREEN_WIDTH - 228, 16, 212, 118)
    _draw_hud_panel(surface, task_rect)
    surface.blit(theme.text("CURRENT TASK", theme.font_small, HUD_MUTED), (task_rect.left + 28, 24))
    pygame.draw.polygon(
        surface,
        HUD_CYAN,
        [
            (task_rect.left + 16, 32),
            (task_rect.left + 20, 28),
            (task_rect.left + 24, 32),
            (task_rect.left + 20, 36),
        ],
    )
    pygame.draw.line(surface, HUD_BORDER, (task_rect.left + 10, 46), (task_rect.right - 10, 46), 1)
    task_title, task_desc = TASK_DESCRIPTIONS.get(
        mode_name, (mode_name.upper(), "Hit targets cleanly")
    )
    tt = theme.text(task_title, theme.font_body, TEXT_PRIMARY)
    surface.blit(tt, tt.get_rect(center=(task_rect.centerx, 66)))
    td = theme.text(task_desc, theme.font_small, HUD_MUTED)
    surface.blit(td, td.get_rect(center=(task_rect.centerx, 100)))

    # 4. Bottom-Left: WEAPON card
    wp_rect = pygame.Rect(16, SCREEN_HEIGHT - 122, 212, 106)
    _draw_hud_panel(surface, wp_rect)
    surface.blit(theme.text("WEAPON", theme.font_small, HUD_MUTED), (26, wp_rect.top + 8))
    pygame.draw.line(surface, HUD_BORDER, (24, wp_rect.top + 28), (220, wp_rect.top + 28), 1)
    surface.blit(theme.text("AK-47", theme.font_body, TEXT_PRIMARY), (26, wp_rect.top + 34))
    surface.blit(theme.text("AMMO:", theme.font_small, HUD_MUTED), (26, wp_rect.top + 62))
    inf_s = theme.text("INF", theme.font_small, TEXT_PRIMARY)
    surface.blit(inf_s, inf_s.get_rect(topright=(218, wp_rect.top + 62)))
    surface.blit(theme.text("FIRE MODE:", theme.font_small, HUD_MUTED), (26, wp_rect.top + 82))
    fm_str = "AUTO" if mode_name == "tracking" else "SEMI"
    fm_s = theme.text(fm_str, theme.font_small, TEXT_PRIMARY)
    surface.blit(fm_s, fm_s.get_rect(topright=(218, wp_rect.top + 82)))

    # 5. Bottom-Center: PRESS C TO START OR RESTART THE TASK
    pill = pygame.Surface((460, 36), pygame.SRCALPHA)
    pygame.draw.polygon(pill, HUD_BG, [(14, 0), (446, 0), (460, 18), (446, 36), (14, 36), (0, 18)])
    pygame.draw.polygon(pill, HUD_BORDER, [(14, 0), (446, 0), (460, 18), (446, 36), (14, 36), (0, 18)], width=1)
    surface.blit(pill, (cx - 230, SCREEN_HEIGHT - 50))

    p1 = theme.text("PRESS", theme.font_small, TEXT_PRIMARY)
    p2 = theme.text("C", theme.font_body, HUD_CYAN)
    p3 = theme.text("TO START OR RESTART THE TASK", theme.font_small, TEXT_PRIMARY)
    total_w = p1.get_width() + 10 + p2.get_width() + 10 + p3.get_width()
    sx = cx - total_w // 2
    cy_p = SCREEN_HEIGHT - 32
    surface.blit(p1, (sx, cy_p - p1.get_height() // 2))
    surface.blit(p2, (sx + p1.get_width() + 10, cy_p - p2.get_height() // 2))
    surface.blit(p3, (sx + p1.get_width() + 20 + p2.get_width(), cy_p - p3.get_height() // 2))


def draw_crosshair(
    surface: pygame.Surface,
    pos: tuple[int, int],
    style: str,
    color: tuple[int, int, int] = SUCCESS,
) -> None:
    """Draw a crisp outlined FPS crosshair at `pos`."""
    x, y = pos
    outline = (16, 20, 26)
    if style == "dot":
        pygame.draw.circle(surface, outline, (x, y), 4)
        pygame.draw.circle(surface, color, (x, y), 2)
    elif style == "circle":
        pygame.draw.circle(surface, outline, (x, y), 9, width=3)
        pygame.draw.circle(surface, color, (x, y), 9, width=1)
        pygame.draw.circle(surface, color, (x, y), 2)
    else:
        gap = 4
        arm = 6
        for dx, dy, ex, ey in (
            (-gap - arm, 0, -gap, 0),
            (gap, 0, gap + arm, 0),
            (0, -gap - arm, 0, -gap),
            (0, gap, 0, gap + arm),
        ):
            pygame.draw.line(surface, outline, (x + dx, y + dy), (x + ex, y + ey), 3)
            pygame.draw.line(surface, color, (x + dx, y + dy), (x + ex, y + ey), 1)
        pygame.draw.circle(surface, color, (x, y), 1)
