"""Main Pygame window, fixed 1280x720 scaled surface, and scene loop."""

from __future__ import annotations

from pathlib import Path

import pygame

from aim_trainer.paths import resource_path, user_data_dir
from aim_trainer.scenes.base import AppContext, Scene
from aim_trainer.scenes.menu import MenuScene
from aim_trainer.services.audio import AudioService
from aim_trainer.services.settings import SettingsService
from aim_trainer.services.storage import Storage
from aim_trainer.ui.theme import SCREEN_HEIGHT, SCREEN_WIDTH, Theme


def run(data_dir: Path | None = None) -> None:
    """Initialize Pygame, load services, and run the main game loop."""
    pygame.init()
    icon_path = resource_path("assets/logo.png")
    if icon_path.exists():
        try:
            pygame.display.set_icon(pygame.image.load(str(icon_path)))
        except pygame.error:
            pass
    screen = pygame.display.set_mode(
        (SCREEN_WIDTH, SCREEN_HEIGHT),
        pygame.SCALED | pygame.RESIZABLE,
    )
    pygame.display.set_caption("RuneShot")
    clock = pygame.time.Clock()

    base_dir = data_dir or user_data_dir()
    settings_service = SettingsService(base_dir / "settings.json")
    settings = settings_service.load()
    storage = Storage(base_dir / "aim_trainer.db")
    audio = AudioService(volume=settings.volume)
    theme = Theme()

    ctx = AppContext(
        theme=theme,
        storage=storage,
        settings_service=settings_service,
        settings=settings,
        audio=audio,
    )
    scene: Scene = MenuScene(ctx)

    running = True
    while running:
        dt = min(clock.tick(240) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            scene.handle_event(event)

        if not running:
            break

        scene.update(dt)
        scene.draw(screen)
        pygame.display.flip()
        if scene.next_scene is not None:
            scene = scene.next_scene

    pygame.quit()
