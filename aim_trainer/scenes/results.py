"""Results scene shown after a completed round."""

from __future__ import annotations

import pygame

from aim_trainer.core.scoring import SessionResult
from aim_trainer.scenes.base import AppContext, Scene
from aim_trainer.ui.buttons import Button
from aim_trainer.ui.theme import (
    ACCENT,
    BG_COLOR,
    PANEL_BORDER,
    PANEL_COLOR,
    PRIMARY_LIGHT,
    SCREEN_WIDTH,
    SUCCESS,
    TEXT_MUTED,
    TEXT_PRIMARY,
    Theme,
)


class ResultsScene:
    """Displays round summary, personal best comparison, and Retry / Menu buttons."""

    def __init__(self, ctx: AppContext, result: SessionResult) -> None:
        self.ctx = ctx
        self.result = result
        self.next_scene: Scene | None = None
        self.best = ctx.storage.personal_best(
            result.mode, result.difficulty, result.duration_s
        )
        self.is_new_best = (
            self.best is not None and result.score >= self.best.score and result.score > 0
        )

        self._buttons = [
            Button(pygame.Rect(420, 566, 200, 54), "RETRY", self._retry, variant="cta"),
            Button(pygame.Rect(660, 566, 200, 54), "Back to Menu", self._menu),
        ]

    def _retry(self) -> None:
        from aim_trainer.scenes.play import PlayScene

        self.next_scene = PlayScene(self.ctx)

    def _menu(self) -> None:
        from aim_trainer.scenes.menu import MenuScene

        self.next_scene = MenuScene(self.ctx)

    def handle_event(self, event: pygame.event.Event) -> None:
        for btn in self._buttons:
            btn.handle_event(event)

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pygame.mouse.set_visible(True)
        surface.fill(BG_COLOR)
        theme = self.ctx.theme
        res = self.result

        title = theme.text("ROUND COMPLETE", theme.font_title, TEXT_PRIMARY)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 74)))

        sub = theme.text(
            f"{res.mode.upper()}  ·  {res.difficulty.upper()}  ·  {int(res.duration_s)}s",
            theme.font_body,
            PRIMARY_LIGHT,
        )
        surface.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, 120)))

        panel = pygame.Rect(330, 158, 620, 370)
        accent_bar = SUCCESS if self.is_new_best else ACCENT
        Theme.draw_card(surface, panel, PANEL_COLOR, PANEL_BORDER, radius=14, accent_top=accent_bar)

        score_surf = theme.text(f"{res.score}", theme.font_countdown, PRIMARY_LIGHT)
        surface.blit(score_surf, score_surf.get_rect(center=(SCREEN_WIDTH // 2, 236)))

        if self.is_new_best:
            pb_text = "NEW PERSONAL BEST"
            pb_color = SUCCESS
        elif self.best is not None:
            pb_text = f"Personal Best: {self.best.score}"
            pb_color = TEXT_MUTED
        else:
            pb_text = "First recorded round"
            pb_color = TEXT_MUTED

        pb_surf = theme.text(pb_text, theme.font_body, pb_color)
        surface.blit(pb_surf, pb_surf.get_rect(center=(SCREEN_WIDTH // 2, 308)))

        rows: list[tuple[str, str]] = [
            ("Accuracy", f"{res.accuracy * 100:.1f}%  ({res.hits}/{res.clicks})"),
        ]
        if res.mean_time_ms is not None:
            rows.append(("Mean Time", f"{res.mean_time_ms:.0f} ms"))
        if res.mean_offset_deg is not None:
            rows.append(("Mean Angular Offset", f"{res.mean_offset_deg:.2f}°"))
        if res.tracking_pct is not None:
            rows.append(("Time on Target", f"{res.tracking_pct:.1f}%"))

        y = 362
        for label, value in rows:
            lbl_s = theme.text(label, theme.font_body, TEXT_MUTED)
            val_s = theme.text(value, theme.font_mono, TEXT_PRIMARY)
            surface.blit(lbl_s, (388, y))
            surface.blit(val_s, val_s.get_rect(topright=(892, y - 2)))
            y += 42

        for btn in self._buttons:
            btn.draw(surface, theme)
