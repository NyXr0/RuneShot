"""Design tokens, glassmorphic cards, and vector icons matching the Hub UI."""

from __future__ import annotations

import pygame

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720

# Deep obsidian + electric blue/cyan palette
BG_COLOR = (10, 15, 24)           # #0A0F18
SIDEBAR_BG = (11, 16, 26, 235)
PANEL_COLOR = (18, 27, 40)        # #121B28
PANEL_GLASS = (16, 24, 36, 210)
PANEL_ALT = (26, 38, 56)          # #1A2638
PANEL_BORDER = (52, 74, 104)      # #344A68
PANEL_BORDER_SUBTLE = (38, 54, 78)

TEXT_PRIMARY = (238, 244, 252)    # #EEF4FC
TEXT_MUTED = (144, 164, 188)      # #90A4BC
PRIMARY = (37, 99, 235)           # #2563EB (Electric Blue)
PRIMARY_LIGHT = (56, 189, 248)    # #38BDF8 (Cyan Glow)
ACCENT = (37, 99, 235)            # Primary CTA Blue
ACCENT_HOVER = (59, 130, 246)     # Hover Blue
SUCCESS = (16, 185, 129)          # #10B981
WARNING = (245, 158, 11)          # #F59E0B
DANGER = (239, 68, 68)            # #EF4444

TARGET_FILL = (238, 106, 20)
TARGET_RING = (255, 228, 234)
TARGET_TRACK_ON = (16, 185, 129)
TARGET_TRACK_OFF = (238, 106, 20)


class Theme:
    """Caches fonts, text renders, and draws glassmorphic cards and icons."""

    def __init__(self) -> None:
        self.font_title = pygame.font.SysFont("bahnschrift,segoeui,arial", 40, bold=True)
        self.font_heading = pygame.font.SysFont("bahnschrift,segoeui,arial", 22, bold=True)
        self.font_body = pygame.font.SysFont("segoeui,arial,sans", 17)
        self.font_small = pygame.font.SysFont("segoeui,arial,sans", 13)
        self.font_mono = pygame.font.SysFont("consolas,couriernew,monospace", 20, bold=True)
        self.font_countdown = pygame.font.SysFont("bahnschrift,segoeui,arial", 96, bold=True)

        self._text_cache: dict[tuple[int, str, tuple[int, int, int]], pygame.Surface] = {}

    def text(
        self,
        content: str,
        font: pygame.font.Font,
        color: tuple[int, int, int] = TEXT_PRIMARY,
    ) -> pygame.Surface:
        """Render and cache text surfaces."""
        key = (id(font), content, color)
        surf = self._text_cache.get(key)
        if surf is None:
            if len(self._text_cache) > 512:
                self._text_cache.clear()
            surf = font.render(content, True, color)
            self._text_cache[key] = surf
        return surf

    @staticmethod
    def draw_card(
        surface: pygame.Surface,
        rect: pygame.Rect,
        bg: tuple[int, int, int] | tuple[int, int, int, int] = PANEL_GLASS,
        border: tuple[int, int, int] = PANEL_BORDER,
        radius: int = 10,
        accent_top: tuple[int, int, int] | None = None,
        border_width: int = 1,
    ) -> None:
        """Draw a translucent glassmorphic card."""
        card = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        fill = bg if len(bg) == 4 else (*bg, 235)
        pygame.draw.rect(card, fill, card.get_rect(), border_radius=radius)
        pygame.draw.rect(card, border, card.get_rect(), width=border_width, border_radius=radius)
        if accent_top is not None:
            bar = pygame.Rect(14, 0, rect.width - 28, 2)
            pygame.draw.rect(card, accent_top, bar, border_radius=1)
        surface.blit(card, rect.topleft)

    @staticmethod
    def draw_icon(
        surface: pygame.Surface,
        kind: str,
        center: tuple[int, int],
        size: int,
        color: tuple[int, int, int],
    ) -> None:
        """Draw crisp vector icons without emojis."""
        cx, cy = center
        r = size // 2
        if kind == "crosshair":
            pygame.draw.circle(surface, color, (cx, cy), r - 2, width=2)
            pygame.draw.circle(surface, color, (cx, cy), max(2, r // 3), width=2)
            for dx, dy in ((0, -r), (0, r), (-r, 0), (r, 0)):
                pygame.draw.line(surface, color, (cx + dx // 2, cy + dy // 2), (cx + dx, cy + dy), 2)
        elif kind == "target":
            pygame.draw.circle(surface, color, (cx, cy), r - 1, width=2)
            pygame.draw.circle(surface, color, (cx, cy), max(3, int(r * 0.55)), width=2)
            pygame.draw.circle(surface, color, (cx, cy), 3)
        elif kind == "precision":
            pygame.draw.circle(surface, color, (cx, cy), r - 2, width=2)
            pygame.draw.line(surface, color, (cx - r, cy), (cx + r, cy), 1)
            pygame.draw.line(surface, color, (cx, cy - r), (cx, cy + r), 1)
            pygame.draw.circle(surface, color, (cx, cy), 2)
        elif kind == "bolt":
            pts = [
                (cx + 2, cy - r + 1),
                (cx - r // 2, cy + 1),
                (cx, cy + 1),
                (cx - 2, cy + r - 1),
                (cx + r // 2, cy - 1),
                (cx, cy - 1),
            ]
            pygame.draw.polygon(surface, color, pts)
        elif kind == "home":
            roof = [(cx, cy - r + 1), (cx + r - 1, cy - 1), (cx - r + 1, cy - 1)]
            pygame.draw.polygon(surface, color, roof)
            pygame.draw.rect(surface, color, pygame.Rect(cx - r + 3, cy - 1, (r - 3) * 2, r))
        elif kind == "chart":
            bw = max(3, r // 3)
            pygame.draw.rect(surface, color, pygame.Rect(cx - r + 2, cy, bw, r - 2))
            pygame.draw.rect(surface, color, pygame.Rect(cx - bw // 2, cy - r // 2, bw, r + r // 2 - 2))
            pygame.draw.rect(surface, color, pygame.Rect(cx + r - bw - 2, cy - r + 3, bw, r * 2 - 5))
        elif kind == "gear":
            pygame.draw.circle(surface, color, (cx, cy), r - 3, width=2)
            pygame.draw.circle(surface, color, (cx, cy), max(2, r // 3))
        elif kind == "exit":
            pygame.draw.rect(surface, color, pygame.Rect(cx - r + 2, cy - r + 2, r, r * 2 - 4), width=2)
            pygame.draw.line(surface, color, (cx - 1, cy), (cx + r - 1, cy), 2)
            pygame.draw.polygon(surface, color, [(cx + r - 1, cy), (cx + r - 5, cy - 4), (cx + r - 5, cy + 4)])
