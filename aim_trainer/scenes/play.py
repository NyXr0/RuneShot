"""3D FPS Play scene with open-air concrete range, AK-47 viewmodel, and mouse-look."""

from __future__ import annotations

import pygame

from aim_trainer.core.session import Session
from aim_trainer.modes.tracking import TrackingMode
from aim_trainer.scenes.base import AppContext, Scene
from aim_trainer.ui.buttons import Button
from aim_trainer.ui.hud import draw_crosshair, draw_hud
from aim_trainer.ui.renderer3d import draw_range_environment, draw_targets_3d
from aim_trainer.ui.theme import (
    ACCENT,
    DANGER,
    PANEL_BORDER,
    PANEL_COLOR,
    PRIMARY,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TEXT_MUTED,
    TEXT_PRIMARY,
    Theme,
)
from aim_trainer.ui.viewmodel import RifleViewmodel


class PlayScene:
    """Runs Countdown -> 3D Mouse-Look Playing (with Paused overlay) -> Results."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx
        self.next_scene: Scene | None = None
        self.mode = ctx.create_mode()
        self.camera = ctx.create_camera()
        self.session = Session(
            mode=self.mode,
            duration_s=float(ctx.settings.round_length_s),
            camera=self.camera,
        )
        self.viewmodel = RifleViewmodel()
        self._state = "countdown"  # "countdown" | "playing" | "paused"
        self._countdown_s = 3.0
        self._last_tick_num = 4
        self._saved = False
        self._hit_flash_s = 0.0
        self._hit_flash_ok = True

        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        self._pause_buttons = [
            Button(pygame.Rect(cx - 120, cy - 42, 240, 50), "RESUME", self._resume, variant="cta"),
            Button(pygame.Rect(cx - 120, cy + 22, 240, 48), "Retry Round", self._retry),
            Button(pygame.Rect(cx - 120, cy + 84, 240, 48), "Quit to Menu", self._quit_to_menu),
        ]

    @staticmethod
    def _set_mouse_lock(locked: bool) -> None:
        pygame.event.set_grab(locked)
        pygame.mouse.set_relative_mode(locked)
        pygame.mouse.set_visible(not locked)

    def _resume(self) -> None:
        if self._state == "paused":
            self.session.resume()
            self._state = "playing"
            pygame.mouse.get_rel()
            self._set_mouse_lock(True)

    def _retry(self) -> None:
        self._set_mouse_lock(False)
        self.next_scene = PlayScene(self.ctx)

    def _quit_to_menu(self) -> None:
        from aim_trainer.scenes.menu import MenuScene

        self._set_mouse_lock(False)
        self.next_scene = MenuScene(self.ctx)

    def _finish_round(self) -> None:
        if self._saved:
            return
        self._saved = True
        self._set_mouse_lock(False)
        result = self.session.result()
        self.ctx.storage.save_session(result)

        from aim_trainer.scenes.results import ResultsScene

        self.next_scene = ResultsScene(self.ctx, result)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_c:
            self._retry()
            return

        if self._state == "paused":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self._resume()
                return
            for btn in self._pause_buttons:
                btn.handle_event(event)
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self._state == "playing":
                self.session.pause()
                self._state = "paused"
                self._set_mouse_lock(False)
            elif self._state == "countdown":
                self._quit_to_menu()
            return

        if self._state == "playing":
            if event.type == pygame.MOUSEMOTION:
                dx, dy = event.rel
                self.session.look(dx, dy)
                self.viewmodel.add_sway(dx, dy)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.viewmodel.trigger_fire()
                record = self.session.click()
                if record is not None:
                    self._hit_flash_s = 0.1
                    self._hit_flash_ok = record.hit
                    self.ctx.audio.play("hit" if record.hit else "miss")

    def update(self, dt: float) -> None:
        self.viewmodel.update(dt)
        if self._hit_flash_s > 0.0:
            self._hit_flash_s = max(0.0, self._hit_flash_s - dt)

        if self._state == "countdown":
            self._countdown_s -= dt
            tick_num = max(1, int(self._countdown_s) + 1)
            if tick_num < self._last_tick_num and self._countdown_s > 0:
                self._last_tick_num = tick_num
                self.ctx.audio.play("tick")
            if self._countdown_s <= 0.0:
                self._state = "playing"
                self.ctx.audio.play("go")
                self.session.start()
                pygame.mouse.get_rel()
                self._set_mouse_lock(True)
            return

        if self._state == "playing":
            held = pygame.mouse.get_pressed(3)[0]
            self.session.update(dt, held)
            if self.session.is_finished:
                self._finish_round()

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.ctx.theme

        draw_range_environment(surface, self.camera)
        is_tracking = isinstance(self.mode, TrackingMode)
        draw_targets_3d(
            surface=surface,
            theme=theme,
            camera=self.camera,
            targets=self.session.targets,
            is_tracking=is_tracking,
            tracking_on_target=(self.mode.is_on_target if is_tracking else False),
        )

        self.viewmodel.draw(surface)

        res = self.session.mode.result(self.session.elapsed_s)
        draw_hud(
            surface=surface,
            theme=theme,
            mode_name=self.ctx.selected_mode,
            difficulty_name=self.ctx.selected_difficulty.value,
            remaining_s=(
                self.session.remaining_s
                if self._state != "countdown"
                else float(self.ctx.settings.round_length_s)
            ),
            elapsed_s=self.session.elapsed_s,
            score=res.score,
            hits=res.hits,
            clicks=res.clicks,
            accuracy=res.accuracy,
            mean_time_ms=res.mean_time_ms,
            tracking_pct=res.tracking_pct if is_tracking else None,
        )

        if self._state == "countdown":
            self._set_mouse_lock(False)
            num = max(1, int(self._countdown_s) + 1)
            cd_surf = theme.text(str(num), theme.font_countdown, ACCENT)
            surface.blit(cd_surf, cd_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 10)))
            hint = theme.text(
                "Mouse rotates camera · Crosshair stays centered · Press C to restart",
                theme.font_body,
                TEXT_MUTED,
            )
            surface.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 72)))
            return

        if self._state == "playing":
            cross_color = (240, 245, 255)
            if self._hit_flash_s > 0.0:
                cross_color = (255, 210, 90) if self._hit_flash_ok else DANGER
            draw_crosshair(
                surface,
                (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
                self.ctx.settings.crosshair_style,
                cross_color,
            )
            return

        if self._state == "paused":
            self._set_mouse_lock(False)
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((8, 12, 22, 185))
            surface.blit(overlay, (0, 0))

            panel = pygame.Rect(SCREEN_WIDTH // 2 - 160, SCREEN_HEIGHT // 2 - 140, 320, 306)
            Theme.draw_card(surface, panel, PANEL_COLOR, PANEL_BORDER, radius=14, accent_top=PRIMARY)

            title = theme.text("PAUSED", theme.font_heading, TEXT_PRIMARY)
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 94)))
            for btn in self._pause_buttons:
                btn.draw(surface, theme)
