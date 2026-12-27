"""Reusable tactical UI button and card-selector widgets."""

from __future__ import annotations

from typing import Callable

import pygame

from aim_trainer.ui.theme import (
    ACCENT,
    ACCENT_HOVER,
    PANEL_ALT,
    PANEL_BORDER,
    PANEL_BORDER_SUBTLE,
    PANEL_COLOR,
    PRIMARY,
    PRIMARY_LIGHT,
    TEXT_MUTED,
    TEXT_PRIMARY,
    Theme,
)


class Button:
    """Clickable button supporting 'default', 'cta', and rich card 'subtitle' modes."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        on_click: Callable[[], None],
        selected: bool = False,
        variant: str = "default",
        subtitle: str = "",
        badge: str = "",
    ) -> None:
        self.rect = rect
        self.label = label
        self.on_click = on_click
        self.selected = selected
        self.variant = variant
        self.subtitle = subtitle
        self.badge = badge
        self.hovered = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.on_click()
                return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        if self.variant == "cta":
            bg = ACCENT_HOVER if self.hovered else ACCENT
            border = (255, 210, 220) if self.hovered else ACCENT_HOVER
            shadow = self.rect.move(0, 3)
            pygame.draw.rect(surface, (45, 10, 25), shadow, border_radius=10)
            pygame.draw.rect(surface, bg, self.rect, border_radius=10)
            pygame.draw.rect(surface, border, self.rect, width=1, border_radius=10)
            label_surf = theme.text(self.label, theme.font_heading, (255, 255, 255))
            surface.blit(label_surf, label_surf.get_rect(center=self.rect.center))
            return

        if self.selected:
            bg = (48, 36, 86) if self.hovered else (38, 30, 72)
            border = PRIMARY_LIGHT if self.hovered else PRIMARY
            border_w = 2
        else:
            bg = PANEL_ALT if self.hovered else PANEL_COLOR
            border = PRIMARY if self.hovered else PANEL_BORDER_SUBTLE
            border_w = 1

        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, border, self.rect, width=border_w, border_radius=10)

        if self.selected and self.subtitle:
            stripe = pygame.Rect(self.rect.left, self.rect.top + 10, 4, self.rect.height - 20)
            pygame.draw.rect(surface, PRIMARY_LIGHT, stripe, border_radius=2)

        if self.subtitle:
            title_s = theme.text(self.label, theme.font_heading, TEXT_PRIMARY)
            sub_s = theme.text(self.subtitle, theme.font_small, TEXT_MUTED)
            surface.blit(title_s, (self.rect.left + 16, self.rect.top + 12))
            surface.blit(sub_s, (self.rect.left + 16, self.rect.top + 44))
            if self.badge:
                badge_s = theme.text(self.badge, theme.font_small, PRIMARY_LIGHT)
                surface.blit(badge_s, badge_s.get_rect(topright=(self.rect.right - 14, self.rect.top + 14)))
        else:
            label_surf = theme.text(self.label, theme.font_body, TEXT_PRIMARY)
            surface.blit(label_surf, label_surf.get_rect(center=self.rect.center))
