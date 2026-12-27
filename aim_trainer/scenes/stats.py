"""Stats scene displaying personal bests and recent sessions from SQLite."""

from __future__ import annotations

import pygame

from aim_trainer.scenes.base import AppContext, Scene
from aim_trainer.ui.buttons import Button
from aim_trainer.ui.theme import (
    ACCENT,
    BG_COLOR,
    PANEL_ALT,
    PANEL_BORDER,
    PANEL_COLOR,
    PRIMARY,
    PRIMARY_LIGHT,
    SCREEN_WIDTH,
    SUCCESS,
    TEXT_MUTED,
    TEXT_PRIMARY,
    Theme,
)


class StatsScene:
    """Shows personal bests and recent session history."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx
        self.next_scene: Scene | None = None
        self.bests = ctx.storage.all_personal_bests()
        self.recent = ctx.storage.recent_sessions(limit=10)
        self._back_btn = Button(
            pygame.Rect(540, 638, 200, 48), "Back to Menu", self._back
        )

    def _back(self) -> None:
        from aim_trainer.scenes.menu import MenuScene

        self.next_scene = MenuScene(self.ctx)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back()
            return
        self._back_btn.handle_event(event)

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pygame.mouse.set_visible(True)
        surface.fill(BG_COLOR)
        theme = self.ctx.theme

        title = theme.text("STATS & PERSONAL BESTS", theme.font_title, TEXT_PRIMARY)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 58)))

        left_panel = pygame.Rect(60, 114, 560, 496)
        right_panel = pygame.Rect(660, 114, 560, 496)
        Theme.draw_card(surface, left_panel, PANEL_COLOR, PANEL_BORDER, radius=14, accent_top=PRIMARY)
        Theme.draw_card(surface, right_panel, PANEL_COLOR, PANEL_BORDER, radius=14, accent_top=ACCENT)

        surface.blit(theme.text("PERSONAL BESTS", theme.font_heading, PRIMARY_LIGHT), (84, 136))
        if not self.bests:
            surface.blit(
                theme.text("No completed rounds yet.", theme.font_body, TEXT_MUTED),
                (84, 195),
            )
        else:
            y = 188
            for idx, row in enumerate(self.bests[:10]):
                if idx % 2 == 0:
                    pygame.draw.rect(surface, PANEL_ALT, pygame.Rect(78, y - 4, 524, 34), border_radius=6)
                label = f"{row.mode.capitalize()} · {row.difficulty.capitalize()} ({int(row.duration_s)}s)"
                val = f"{row.score} pts · {row.accuracy * 100:.0f}%"
                surface.blit(theme.text(label, theme.font_body, TEXT_PRIMARY), (88, y))
                val_s = theme.text(val, theme.font_small, SUCCESS)
                surface.blit(val_s, val_s.get_rect(topright=(592, y + 3)))
                y += 38

        surface.blit(theme.text("RECENT ROUNDS", theme.font_heading, ACCENT), (684, 136))
        if not self.recent:
            surface.blit(
                theme.text("Play a round to see history.", theme.font_body, TEXT_MUTED),
                (684, 195),
            )
        else:
            y = 188
            for idx, row in enumerate(self.recent[:10]):
                if idx % 2 == 0:
                    pygame.draw.rect(surface, PANEL_ALT, pygame.Rect(678, y - 4, 524, 34), border_radius=6)
                label = f"{row.mode.capitalize()} · {row.difficulty.capitalize()} ({int(row.duration_s)}s)"
                val = f"{row.score} pts · {row.accuracy * 100:.0f}%"
                surface.blit(theme.text(label, theme.font_body, TEXT_PRIMARY), (688, y))
                val_s = theme.text(val, theme.font_small, TEXT_MUTED)
                surface.blit(val_s, val_s.get_rect(topright=(1192, y + 3)))
                y += 38

        self._back_btn.draw(surface, theme)
