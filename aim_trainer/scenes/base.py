"""Scene protocol and shared application context."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import pygame

from aim_trainer.core.camera import Camera
from aim_trainer.core.scoring import Difficulty
from aim_trainer.core.spawner import RangeBounds, Spawner
from aim_trainer.modes.base import GameMode
from aim_trainer.modes.flick import FlickMode
from aim_trainer.modes.precision import PrecisionMode
from aim_trainer.modes.reflex import ReflexMode
from aim_trainer.modes.tracking import TrackingMode
from aim_trainer.services.audio import AudioService
from aim_trainer.services.settings import Settings, SettingsService
from aim_trainer.services.storage import Storage
from aim_trainer.ui.theme import Theme

MODE_REGISTRY: dict[str, type] = {
    "flick": FlickMode,
    "precision": PrecisionMode,
    "reflex": ReflexMode,
    "tracking": TrackingMode,
}


class Scene(Protocol):
    """Screen interface driven by the main loop in app.py."""

    next_scene: Scene | None

    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, surface: pygame.Surface) -> None: ...


@dataclass
class AppContext:
    """Shared services and user selection passed between scenes."""

    theme: Theme
    storage: Storage
    settings_service: SettingsService
    settings: Settings
    audio: AudioService
    selected_mode: str = "flick"
    selected_difficulty: Difficulty = Difficulty.MEDIUM

    def create_mode(self) -> GameMode:
        spawner = Spawner(bounds=RangeBounds())
        mode_cls = MODE_REGISTRY[self.selected_mode]
        return mode_cls(self.selected_difficulty, spawner)

    def create_camera(self) -> Camera:
        return Camera(
            fov_deg=self.settings.fov_deg,
            sensitivity=self.settings.sensitivity,
        )
