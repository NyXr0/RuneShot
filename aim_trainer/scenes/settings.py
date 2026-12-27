"""Settings scene with sensitivity, FOV, volume, crosshair preview, and round length."""

from __future__ import annotations

import pygame

from aim_trainer.scenes.base import AppContext, Scene
from aim_trainer.services.settings import (
    VALID_CROSSHAIRS,
    VALID_ROUND_LENGTHS,
    Settings,
)
from aim_trainer.ui.buttons import Button
from aim_trainer.ui.hud import draw_crosshair
from aim_trainer.ui.theme import (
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


class SettingsScene:
    """Allows editing and saving user settings with live crosshair preview."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx
        self.next_scene: Scene | None = None
        self._buttons: list[Button] = []
        self._rebuild_buttons()

    def _rebuild_buttons(self) -> None:
        self._buttons.clear()
        s = self.ctx.settings

        # Sensitivity controls
        self._buttons.append(
            Button(pygame.Rect(610, 154, 54, 42), "-", lambda: self._change_sens(-0.05))
        )
        self._buttons.append(
            Button(pygame.Rect(806, 154, 54, 42), "+", lambda: self._change_sens(0.05))
        )

        # FOV controls
        self._buttons.append(
            Button(pygame.Rect(610, 218, 54, 42), "-", lambda: self._change_fov(-5.0))
        )
        self._buttons.append(
            Button(pygame.Rect(806, 218, 54, 42), "+", lambda: self._change_fov(5.0))
        )

        # Volume controls
        self._buttons.append(
            Button(pygame.Rect(610, 282, 54, 42), "-", lambda: self._change_volume(-0.1))
        )
        self._buttons.append(
            Button(pygame.Rect(806, 282, 54, 42), "+", lambda: self._change_volume(0.1))
        )

        # Crosshair style
        for idx, style in enumerate(VALID_CROSSHAIRS):
            self._buttons.append(
                Button(
                    pygame.Rect(520 + idx * 114, 354, 104, 42),
                    style.capitalize(),
                    lambda st=style: self._set_crosshair(st),
                    selected=(s.crosshair_style == style),
                )
            )

        # Round length
        for idx, length in enumerate(VALID_ROUND_LENGTHS):
            self._buttons.append(
                Button(
                    pygame.Rect(520 + idx * 114, 424, 104, 42),
                    f"{length}s",
                    lambda ln=length: self._set_round_length(ln),
                    selected=(s.round_length_s == length),
                )
            )

        self._buttons.append(
            Button(pygame.Rect(420, 544, 200, 50), "Reset Defaults", self._reset_defaults)
        )
        self._buttons.append(
            Button(pygame.Rect(660, 544, 200, 50), "Back to Menu", self._back, variant="cta")
        )

    def _save_and_refresh(self, new_settings: Settings) -> None:
        self.ctx.settings = new_settings.normalized()
        self.ctx.audio.set_volume(self.ctx.settings.volume)
        self.ctx.settings_service.save(self.ctx.settings)
        self._rebuild_buttons()

    def _change_sens(self, delta: float) -> None:
        s = self.ctx.settings
        self._save_and_refresh(
            Settings(
                volume=s.volume,
                crosshair_style=s.crosshair_style,
                round_length_s=s.round_length_s,
                sensitivity=round(s.sensitivity + delta, 2),
                fov_deg=s.fov_deg,
            )
        )

    def _change_fov(self, delta: float) -> None:
        s = self.ctx.settings
        self._save_and_refresh(
            Settings(
                volume=s.volume,
                crosshair_style=s.crosshair_style,
                round_length_s=s.round_length_s,
                sensitivity=s.sensitivity,
                fov_deg=round(s.fov_deg + delta, 1),
            )
        )

    def _change_volume(self, delta: float) -> None:
        s = self.ctx.settings
        self._save_and_refresh(
            Settings(
                volume=round(s.volume + delta, 2),
                crosshair_style=s.crosshair_style,
                round_length_s=s.round_length_s,
                sensitivity=s.sensitivity,
                fov_deg=s.fov_deg,
            )
        )
        self.ctx.audio.play("tick")

    def _set_crosshair(self, style: str) -> None:
        s = self.ctx.settings
        self._save_and_refresh(
            Settings(
                volume=s.volume,
                crosshair_style=style,
                round_length_s=s.round_length_s,
                sensitivity=s.sensitivity,
                fov_deg=s.fov_deg,
            )
        )

    def _set_round_length(self, length: int) -> None:
        s = self.ctx.settings
        self._save_and_refresh(
            Settings(
                volume=s.volume,
                crosshair_style=s.crosshair_style,
                round_length_s=length,
                sensitivity=s.sensitivity,
                fov_deg=s.fov_deg,
            )
        )

    def _reset_defaults(self) -> None:
        self._save_and_refresh(Settings())

    def _back(self) -> None:
        from aim_trainer.scenes.menu import MenuScene

        self.next_scene = MenuScene(self.ctx)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back()
            return
        for btn in self._buttons:
            btn.handle_event(event)

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pygame.mouse.set_visible(True)
        surface.fill(BG_COLOR)
        theme = self.ctx.theme

        title = theme.text("SETTINGS", theme.font_title, TEXT_PRIMARY)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 66)))

        panel = pygame.Rect(240, 120, 800, 386)
        Theme.draw_card(surface, panel, PANEL_COLOR, PANEL_BORDER, radius=14, accent_top=PRIMARY)

        # Labels & tabular readouts
        surface.blit(theme.text("Mouse Sensitivity", theme.font_body, TEXT_MUTED), (290, 162))
        sens_s = theme.text(f"{self.ctx.settings.sensitivity:.2f}", theme.font_mono, PRIMARY_LIGHT)
        surface.blit(sens_s, sens_s.get_rect(center=(735, 175)))

        surface.blit(theme.text("Field of View (FOV)", theme.font_body, TEXT_MUTED), (290, 226))
        fov_s = theme.text(f"{self.ctx.settings.fov_deg:.0f}°", theme.font_mono, PRIMARY_LIGHT)
        surface.blit(fov_s, fov_s.get_rect(center=(735, 239)))

        surface.blit(theme.text("Sound Volume", theme.font_body, TEXT_MUTED), (290, 290))
        vol_s = theme.text(f"{int(round(self.ctx.settings.volume * 100))}%", theme.font_mono, PRIMARY_LIGHT)
        surface.blit(vol_s, vol_s.get_rect(center=(735, 303)))

        surface.blit(theme.text("Crosshair Style", theme.font_body, TEXT_MUTED), (290, 362))
        surface.blit(theme.text("Round Length", theme.font_body, TEXT_MUTED), (290, 432))

        # Live crosshair preview box
        preview_rect = pygame.Rect(900, 344, 100, 100)
        Theme.draw_card(surface, preview_rect, PANEL_ALT, PANEL_BORDER, radius=10)
        draw_crosshair(surface, preview_rect.center, self.ctx.settings.crosshair_style, SUCCESS)
        pv_lbl = theme.text("PREVIEW", theme.font_small, TEXT_MUTED)
        surface.blit(pv_lbl, pv_lbl.get_rect(center=(preview_rect.centerx, preview_rect.bottom + 16)))

        for btn in self._buttons:
            btn.draw(surface, theme)
