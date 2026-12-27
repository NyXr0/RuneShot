"""Aimlabs-inspired Hub MenuScene with live 3D range backdrop, Quick Play, Challenges, and Stats."""

from __future__ import annotations

import math

import pygame

from aim_trainer.core.camera import Camera
from aim_trainer.core.scoring import DIFFICULTIES, Difficulty
from aim_trainer.core.target import Target
from aim_trainer.paths import resource_path
from aim_trainer.scenes.base import AppContext, Scene
from aim_trainer.ui.renderer3d import draw_range_environment, draw_targets_3d
from aim_trainer.ui.theme import (
    ACCENT,
    ACCENT_HOVER,
    PANEL_ALT,
    PANEL_BORDER,
    PANEL_BORDER_SUBTLE,
    PANEL_GLASS,
    PRIMARY,
    PRIMARY_LIGHT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SIDEBAR_BG,
    SUCCESS,
    TEXT_MUTED,
    TEXT_PRIMARY,
    Theme,
)

QUICK_PLAY_MODES: list[tuple[str, str, str, str, str]] = [
    ("flick", "GRIDSHOT", "Flick", "High intensity\ntarget switching", "crosshair"),
    ("tracking", "SPHERETRACK", "Tracking", "Smooth tracking\nprecision", "target"),
    ("precision", "MICROSHOT", "Precision", "Small targets,\nbig challenge", "precision"),
    ("reflex", "REFLEX", "Reaction", "Fast spawn &\ntiming test", "bolt"),
]

RECOMMENDED_ITEMS: list[tuple[str, Difficulty, str, str]] = [
    ("flick", Difficulty.EASY, "WARMUP FLICK", "Easy · 30s"),
    ("flick", Difficulty.MEDIUM, "FLICKSHOT FRENZY", "Medium · 30s"),
    ("tracking", Difficulty.MEDIUM, "SPEED TRACK", "Tracking"),
    ("precision", Difficulty.HARD, "PRECISION MICRO", "Hard · Small"),
]


class MenuScene:
    """Hub main menu matching the Aimlabs-style reference layout."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx
        self.next_scene: Scene | None = None
        self._time = 0.0
        self._hover_id: str | None = None

        # Live 3D backdrop camera & decorative orange spheres
        self._bg_camera = Camera(yaw_rad=-0.12, pitch_rad=0.02, fov_deg=100.0)
        self._bg_targets = [
            Target(x=-2.2, y=0.6, z=11.5, radius=0.38, born_at=0.0),
            Target(x=0.8, y=1.3, z=12.2, radius=0.38, born_at=0.0),
            Target(x=2.4, y=0.2, z=10.8, radius=0.38, born_at=0.0),
            Target(x=0.1, y=-0.3, z=11.0, radius=0.38, born_at=0.0),
        ]

        # Cached DB metrics (queried once on enter, never per-frame)
        self._recent = ctx.storage.recent_sessions(limit=20)
        self._bests = ctx.storage.all_personal_bests()
        self._high_score = max((s.score for s in self._bests), default=0)
        self._avg_acc = (
            sum(s.accuracy for s in self._recent) / len(self._recent)
            if self._recent
            else 0.0
        )
        self._total_rounds = len(self._recent)
        self._total_xp = sum(max(100, s.score // 2) for s in self._recent)
        self._level = 1 + self._total_xp // 2500
        self._xp_in_level = self._total_xp % 2500

        # Pre-render backdrop scrim & mini thumbnails
        self._scrim = self._build_scrim()
        self._mini_thumb = self._build_mini_range_thumb()
        self._rifle_icon = self._build_mini_rifle()
        self._brand_logo = self._load_brand_logo()

        # Clickable hitboxes
        self._hitboxes: list[tuple[str, pygame.Rect, callable]] = []
        self._build_hitboxes()

    @staticmethod
    def _load_brand_logo() -> pygame.Surface | None:
        logo_path = resource_path("assets/logo.png")
        if not logo_path.exists():
            return None
        try:
            img = pygame.image.load(str(logo_path)).convert_alpha()
            w, h = img.get_size()
            emblem = img.subsurface(pygame.Rect(int(w * 0.14), int(h * 0.04), int(w * 0.72), int(h * 0.72)))
            return pygame.transform.smoothscale(emblem, (40, 40))
        except pygame.error:
            return None

    @staticmethod
    def _build_scrim() -> pygame.Surface:
        scrim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        scrim.fill((8, 12, 20, 125))
        return scrim

    @staticmethod
    def _build_mini_range_thumb() -> pygame.Surface:
        surf = pygame.Surface((144, 54))
        cam = Camera(yaw_rad=0.0, pitch_rad=0.0, fov_deg=95.0)
        # Render scaled-down preview
        full = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        draw_range_environment(full, cam)
        targets = [
            Target(-1.5, 0.4, 11.0, 0.42, 0.0),
            Target(0.2, 0.9, 12.0, 0.42, 0.0),
            Target(1.6, 0.1, 10.5, 0.42, 0.0),
        ]
        draw_targets_3d(full, Theme(), cam, targets)
        pygame.transform.smoothscale(full, (144, 54), surf)
        return surf

    @staticmethod
    def _build_mini_rifle() -> pygame.Surface:
        surf = pygame.Surface((96, 30), pygame.SRCALPHA)
        col = (165, 180, 200)
        pygame.draw.polygon(surf, col, [(6, 13), (62, 13), (62, 18), (6, 16)])
        pygame.draw.polygon(surf, col, [(28, 11), (66, 11), (66, 20), (28, 20)])
        pygame.draw.polygon(surf, col, [(42, 20), (50, 20), (46, 28), (39, 28)])
        pygame.draw.polygon(surf, col, [(66, 12), (90, 10), (90, 22), (66, 19)])
        pygame.draw.rect(surf, col, pygame.Rect(54, 7, 10, 4))
        return surf

    def _build_hitboxes(self) -> None:
        self._hitboxes.clear()

        # Sidebar nav
        nav_items = [
            ("nav_home", pygame.Rect(16, 104, 194, 42), lambda: None),
            ("nav_train", pygame.Rect(16, 154, 194, 42), self._start_round),
            ("nav_stats", pygame.Rect(16, 204, 194, 42), self._open_stats),
            ("nav_settings", pygame.Rect(16, 254, 194, 42), self._open_settings),
            ("nav_exit", pygame.Rect(16, 304, 194, 42), self._quit_app),
        ]
        self._hitboxes.extend(nav_items)

        # Quick Play 4 mode cards
        for idx, (mode_key, *_rest) in enumerate(QUICK_PLAY_MODES):
            rect = pygame.Rect(256 + idx * 160, 232, 148, 176)
            self._hitboxes.append(
                (f"mode_{mode_key}", rect, lambda k=mode_key: self._select_mode(k))
            )

        # Play CTA + Difficulty pills
        self._hitboxes.append(("play_cta", pygame.Rect(256, 424, 190, 46), self._start_round))
        for idx, diff in enumerate((Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD)):
            rect = pygame.Rect(464 + idx * 102, 428, 94, 38)
            self._hitboxes.append(
                (f"diff_{diff.value}", rect, lambda d=diff: self._select_diff(d))
            )

        # Recommended cards
        for idx, (m_key, diff, *_r) in enumerate(RECOMMENDED_ITEMS):
            rect = pygame.Rect(256 + idx * 160, 520, 148, 104)
            self._hitboxes.append(
                (f"rec_{idx}", rect, lambda mk=m_key, df=diff: self._launch_preset(mk, df))
            )

        # Top-right utility buttons
        self._hitboxes.append(("top_stats", pygame.Rect(1112, 24, 42, 42), self._open_stats))
        self._hitboxes.append(("top_settings", pygame.Rect(1162, 24, 42, 42), self._open_settings))
        self._hitboxes.append(("top_exit", pygame.Rect(1212, 24, 42, 42), self._quit_app))

        # View all stats link
        self._hitboxes.append(("view_stats", pygame.Rect(1136, 336, 108, 24), self._open_stats))

        # Bottom bar Change / Settings
        self._hitboxes.append(("bottom_change", pygame.Rect(408, 666, 98, 32), self._open_settings))
        self._hitboxes.append(("bottom_right", pygame.Rect(912, 654, 344, 52), self._open_settings))

    def _select_mode(self, mode_key: str) -> None:
        self.ctx.selected_mode = mode_key

    def _select_diff(self, diff: Difficulty) -> None:
        self.ctx.selected_difficulty = diff

    def _launch_preset(self, mode_key: str, diff: Difficulty) -> None:
        self.ctx.selected_mode = mode_key
        self.ctx.selected_difficulty = diff
        self._start_round()

    def _start_round(self) -> None:
        from aim_trainer.scenes.play import PlayScene

        self.next_scene = PlayScene(self.ctx)

    def _open_stats(self) -> None:
        from aim_trainer.scenes.stats import StatsScene

        self.next_scene = StatsScene(self.ctx)

    def _open_settings(self) -> None:
        from aim_trainer.scenes.settings import SettingsScene

        self.next_scene = SettingsScene(self.ctx)

    @staticmethod
    def _quit_app() -> None:
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self._hover_id = None
            for hid, rect, _cb in self._hitboxes:
                if rect.collidepoint(event.pos):
                    self._hover_id = hid
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for _hid, rect, cb in self._hitboxes:
                if rect.collidepoint(event.pos):
                    cb()
                    return

    def update(self, dt: float) -> None:
        self._time += dt
        self._bg_camera.yaw_rad = -0.10 + math.sin(self._time * 0.25) * 0.06
        self._bg_camera.pitch_rad = 0.02 + math.cos(self._time * 0.2) * 0.02

    def draw(self, surface: pygame.Surface) -> None:
        pygame.mouse.set_visible(True)
        theme = self.ctx.theme

        # 1. Live 3D Range Backdrop + Scrim
        draw_range_environment(surface, self._bg_camera)
        draw_targets_3d(surface, theme, self._bg_camera, self._bg_targets)
        surface.blit(self._scrim, (0, 0))

        # 2. Left Sidebar
        sidebar = pygame.Surface((226, SCREEN_HEIGHT), pygame.SRCALPHA)
        sidebar.fill(SIDEBAR_BG)
        pygame.draw.line(sidebar, PANEL_BORDER_SUBTLE, (225, 0), (225, SCREEN_HEIGHT), 1)
        surface.blit(sidebar, (0, 0))

        # Brand
        if self._brand_logo is not None:
            surface.blit(self._brand_logo, (18, 26))
        else:
            Theme.draw_icon(surface, "crosshair", (40, 44), 28, PRIMARY_LIGHT)
        b1 = theme.text("RUNE", theme.font_heading, TEXT_PRIMARY)
        b2 = theme.text("SHOT", theme.font_heading, PRIMARY_LIGHT)
        surface.blit(b1, (64, 28))
        surface.blit(b2, (64 + b1.get_width() + 2, 28))
        surface.blit(theme.text("TRAIN. IMPROVE. HIT.", theme.font_small, TEXT_MUTED), (64, 54))

        nav_defs = [
            ("nav_home", "HOME", "home", True),
            ("nav_train", "TRAIN", "crosshair", False),
            ("nav_stats", "STATS", "chart", False),
            ("nav_settings", "SETTINGS", "gear", False),
            ("nav_exit", "EXIT", "exit", False),
        ]
        for hid, label, icon, active in nav_defs:
            rect = next(r for i, r, _ in self._hitboxes if i == hid)
            hovered = self._hover_id == hid
            if active:
                Theme.draw_card(surface, rect, PRIMARY, PRIMARY_LIGHT, radius=8)
                col = (255, 255, 255)
            elif hovered:
                Theme.draw_card(surface, rect, PANEL_ALT, PANEL_BORDER, radius=8)
                col = TEXT_PRIMARY
            else:
                col = TEXT_MUTED
            Theme.draw_icon(surface, icon, (rect.left + 24, rect.centery), 18, col)
            surface.blit(theme.text(label, theme.font_body, col), (rect.left + 48, rect.centery - 10))

        # Profile card bottom-left
        prof_rect = pygame.Rect(14, 560, 198, 80)
        Theme.draw_card(surface, prof_rect, PANEL_GLASS, PANEL_BORDER_SUBTLE, radius=10)
        Theme.draw_icon(surface, "target", (42, 592), 24, PRIMARY_LIGHT)
        surface.blit(theme.text("PLAYER_01", theme.font_body, TEXT_PRIMARY), (66, 574))
        surface.blit(theme.text(f"Level {self._level}", theme.font_small, TEXT_MUTED), (66, 596))
        bar_bg = pygame.Rect(26, 622, 174, 6)
        pygame.draw.rect(surface, PANEL_ALT, bar_bg, border_radius=3)
        xp_w = max(8, int(174 * (self._xp_in_level / 2500)))
        pygame.draw.rect(surface, PRIMARY_LIGHT, pygame.Rect(26, 622, xp_w, 6), border_radius=3)

        # 3. Center Hero & Quick Play
        surface.blit(theme.text("WELCOME BACK", theme.font_small, TEXT_MUTED), (256, 74))
        surface.blit(theme.text("PLAYER_01", theme.font_title, TEXT_PRIMARY), (256, 94))
        surface.blit(theme.text("Ready to improve your aim?", theme.font_body, TEXT_MUTED), (256, 142))

        Theme.draw_icon(surface, "bolt", (264, 206), 14, PRIMARY_LIGHT)
        surface.blit(theme.text("QUICK PLAY", theme.font_small, TEXT_PRIMARY), (278, 198))

        for mode_key, title, sub, desc, icon in QUICK_PLAY_MODES:
            rect = next(r for i, r, _ in self._hitboxes if i == f"mode_{mode_key}")
            selected = self.ctx.selected_mode == mode_key
            hovered = self._hover_id == f"mode_{mode_key}"
            border = PRIMARY_LIGHT if selected else (PANEL_BORDER if hovered else PANEL_BORDER_SUBTLE)
            bg = (24, 38, 60, 230) if selected else PANEL_GLASS
            Theme.draw_card(surface, rect, bg, border, radius=10, border_width=2 if selected else 1)

            Theme.draw_icon(
                surface,
                icon,
                (rect.centerx, rect.top + 42),
                36,
                PRIMARY_LIGHT if selected else TEXT_PRIMARY,
            )
            ts = theme.text(title, theme.font_body, TEXT_PRIMARY)
            surface.blit(ts, ts.get_rect(center=(rect.centerx, rect.top + 88)))
            ss = theme.text(sub, theme.font_small, PRIMARY_LIGHT if selected else TEXT_MUTED)
            surface.blit(ss, ss.get_rect(center=(rect.centerx, rect.top + 108)))

            for li, line in enumerate(desc.split("\n")):
                ls = theme.text(line, theme.font_small, TEXT_MUTED)
                surface.blit(ls, ls.get_rect(center=(rect.centerx, rect.top + 136 + li * 16)))

        # PLAY > CTA & Difficulty Pills
        play_rect = next(r for i, r, _ in self._hitboxes if i == "play_cta")
        play_bg = ACCENT_HOVER if self._hover_id == "play_cta" else ACCENT
        Theme.draw_card(surface, play_rect, play_bg, PRIMARY_LIGHT, radius=8)
        ps = theme.text("PLAY   >", theme.font_heading, (255, 255, 255))
        surface.blit(ps, ps.get_rect(center=play_rect.center))

        for diff in (Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD):
            d_rect = next(r for i, r, _ in self._hitboxes if i == f"diff_{diff.value}")
            d_sel = self.ctx.selected_difficulty == diff
            d_hov = self._hover_id == f"diff_{diff.value}"
            Theme.draw_card(
                surface,
                d_rect,
                PANEL_ALT if (d_sel or d_hov) else PANEL_GLASS,
                PRIMARY_LIGHT if d_sel else PANEL_BORDER_SUBTLE,
                radius=8,
                border_width=2 if d_sel else 1,
            )
            ds = theme.text(
                DIFFICULTIES[diff].name.upper(),
                theme.font_small,
                PRIMARY_LIGHT if d_sel else TEXT_MUTED,
            )
            surface.blit(ds, ds.get_rect(center=d_rect.center))

        # Recommended Row
        surface.blit(theme.text("RECOMMENDED FOR YOU", theme.font_small, TEXT_PRIMARY), (256, 494))
        for idx, (_mk, _df, r_title, r_sub) in enumerate(RECOMMENDED_ITEMS):
            r_rect = next(r for i, r, _ in self._hitboxes if i == f"rec_{idx}")
            r_hov = self._hover_id == f"rec_{idx}"
            Theme.draw_card(
                surface,
                r_rect,
                PANEL_GLASS,
                PRIMARY_LIGHT if r_hov else PANEL_BORDER_SUBTLE,
                radius=8,
            )
            surface.blit(self._mini_thumb, (r_rect.left + 2, r_rect.top + 2))
            surface.blit(theme.text(r_title, theme.font_small, TEXT_PRIMARY), (r_rect.left + 8, r_rect.top + 62))
            surface.blit(theme.text(r_sub, theme.font_small, TEXT_MUTED), (r_rect.left + 8, r_rect.top + 80))

        # 4. Right Column: Top Icons, Daily Challenges, Your Stats + Chart
        for hid, icon in (("top_stats", "chart"), ("top_settings", "gear"), ("top_exit", "exit")):
            u_rect = next(r for i, r, _ in self._hitboxes if i == hid)
            u_hov = self._hover_id == hid
            Theme.draw_card(
                surface,
                u_rect,
                PANEL_ALT if u_hov else PANEL_GLASS,
                PRIMARY_LIGHT if u_hov else PANEL_BORDER_SUBTLE,
                radius=8,
            )
            Theme.draw_icon(surface, icon, u_rect.center, 18, TEXT_PRIMARY)

        # Daily Challenges card
        ch_rect = pygame.Rect(912, 84, 344, 222)
        Theme.draw_card(surface, ch_rect, PANEL_GLASS, PANEL_BORDER_SUBTLE, radius=10)
        surface.blit(theme.text("DAILY CHALLENGES", theme.font_small, TEXT_PRIMARY), (928, 98))
        surface.blit(theme.text("ACTIVE", theme.font_small, PRIMARY_LIGHT), (1196, 98))

        best_acc_pct = max((int(s.accuracy * 100) for s in self._recent), default=0)
        challenges = [
            ("PLAY 3 ROUNDS", min(3, self._total_rounds), 3, "1,000 XP"),
            ("SCORE 1,500 PTS", min(1500, self._high_score), 1500, "1,500 XP"),
            ("GET 85% ACCURACY", 1 if best_acc_pct >= 85 else 0, 1, "1,500 XP"),
        ]
        cy = 128
        for c_title, cur, goal, xp_lbl in challenges:
            box = pygame.Rect(926, cy, 316, 48)
            Theme.draw_card(surface, box, PANEL_ALT, PANEL_BORDER_SUBTLE, radius=6)
            surface.blit(theme.text(c_title, theme.font_small, TEXT_PRIMARY), (936, cy + 8))
            surface.blit(theme.text(xp_lbl, theme.font_small, PRIMARY_LIGHT), (1174, cy + 8))
            pbar_bg = pygame.Rect(936, cy + 32, 200, 5)
            pygame.draw.rect(surface, (16, 22, 34), pbar_bg, border_radius=3)
            fill_w = int(200 * (cur / goal)) if goal > 0 else 0
            if fill_w > 0:
                pygame.draw.rect(surface, SUCCESS if cur >= goal else PRIMARY_LIGHT, pygame.Rect(936, cy + 32, fill_w, 5), border_radius=3)
            prog_s = theme.text(f"{cur}/{goal}", theme.font_small, TEXT_MUTED)
            surface.blit(prog_s, prog_s.get_rect(topright=(1232, cy + 26)))
            cy += 56

        # Your Stats card + Sparkline
        st_rect = pygame.Rect(912, 322, 344, 318)
        Theme.draw_card(surface, st_rect, PANEL_GLASS, PANEL_BORDER_SUBTLE, radius=10)
        surface.blit(theme.text("YOUR STATS", theme.font_small, TEXT_PRIMARY), (928, 336))
        v_col = PRIMARY_LIGHT if self._hover_id == "view_stats" else TEXT_MUTED
        vs = theme.text("VIEW ALL STATS", theme.font_small, v_col)
        surface.blit(vs, vs.get_rect(topright=(1240, 336)))

        stat_tiles = [
            ("HIGH SCORE", f"{self._high_score:,}"),
            ("ACCURACY", f"{self._avg_acc * 100:.1f}%"),
            ("ROUNDS", f"{self._total_rounds}"),
        ]
        for idx, (s_lbl, s_val) in enumerate(stat_tiles):
            tile = pygame.Rect(926 + idx * 108, 366, 100, 66)
            Theme.draw_card(surface, tile, PANEL_ALT, PANEL_BORDER_SUBTLE, radius=8)
            ls = theme.text(s_lbl, theme.font_small, TEXT_MUTED)
            surface.blit(ls, ls.get_rect(center=(tile.centerx, tile.top + 20)))
            vals = theme.text(s_val, theme.font_heading, TEXT_PRIMARY)
            surface.blit(vals, vals.get_rect(center=(tile.centerx, tile.top + 44)))

        surface.blit(theme.text("SCORE OVER TIME", theme.font_small, TEXT_MUTED), (928, 448))
        chart_rect = pygame.Rect(928, 474, 312, 144)
        for gy in range(4):
            y_line = chart_rect.top + gy * 44
            pygame.draw.line(surface, PANEL_BORDER_SUBTLE, (chart_rect.left, y_line), (chart_rect.right, y_line), 1)

        scores = [s.score for s in reversed(self._recent[:8])]
        if len(scores) >= 2:
            max_sc = max(max(scores), 100)
            pts = []
            for i, sc in enumerate(scores):
                px = chart_rect.left + int(i * (chart_rect.width / (len(scores) - 1)))
                py = chart_rect.bottom - 12 - int((sc / max_sc) * (chart_rect.height - 24))
                pts.append((px, py))
            pygame.draw.lines(surface, PRIMARY_LIGHT, False, pts, 3)
            for px, py in pts:
                pygame.draw.circle(surface, PRIMARY_LIGHT, (px, py), 5)
                pygame.draw.circle(surface, TEXT_PRIMARY, (px, py), 2)
        else:
            no_data = theme.text("Play 2+ rounds to plot score trend", theme.font_small, TEXT_MUTED)
            surface.blit(no_data, no_data.get_rect(center=chart_rect.center))

        # 5. Bottom Bar
        bot_left = pygame.Rect(14, 654, 510, 52)
        Theme.draw_card(surface, bot_left, PANEL_GLASS, PANEL_BORDER_SUBTLE, radius=10)
        surface.blit(theme.text("CURRENT", theme.font_small, TEXT_MUTED), (28, 664))
        surface.blit(theme.text("LOADOUT", theme.font_small, TEXT_MUTED), (28, 680))
        surface.blit(self._rifle_icon, (108, 665))
        surface.blit(theme.text("AK-47", theme.font_small, TEXT_PRIMARY), (222, 672))

        chg_rect = next(r for i, r, _ in self._hitboxes if i == "bottom_change")
        Theme.draw_card(
            surface,
            chg_rect,
            PANEL_ALT,
            PRIMARY_LIGHT if self._hover_id == "bottom_change" else PANEL_BORDER,
            radius=6,
        )
        cs = theme.text("CHANGE", theme.font_small, TEXT_PRIMARY)
        surface.blit(cs, cs.get_rect(center=chg_rect.center))

        bot_right = next(r for i, r, _ in self._hitboxes if i == "bottom_right")
        Theme.draw_card(
            surface,
            bot_right,
            PANEL_GLASS,
            PRIMARY_LIGHT if self._hover_id == "bottom_right" else PANEL_BORDER_SUBTLE,
            radius=10,
        )
        Theme.draw_icon(surface, "gear", (bot_right.left + 26, bot_right.centery), 18, PRIMARY_LIGHT)
        surface.blit(
            theme.text(
                f"SENS {self.ctx.settings.sensitivity:.2f}  ·  FOV {self.ctx.settings.fov_deg:.0f}°",
                theme.font_small,
                TEXT_PRIMARY,
            ),
            (bot_right.left + 48, bot_right.top + 10),
        )
        surface.blit(
            theme.text(
                f"Crosshair: {self.ctx.settings.crosshair_style.capitalize()} · {self.ctx.settings.round_length_s}s",
                theme.font_small,
                TEXT_MUTED,
            ),
            (bot_right.left + 48, bot_right.top + 28),
        )
