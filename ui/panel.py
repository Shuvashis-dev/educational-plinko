"""Base panel class for UI components."""

import pygame
from typing import Optional


class Panel:
    """Base class for all UI panels."""

    def __init__(self, rect: pygame.Rect, bg_color: tuple = (22, 33, 62)):
        self.rect = rect
        self.bg_color = bg_color
        self.surface = pygame.Surface((rect.width, rect.height))
        self.visible = True

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        pass

    def draw(self, target_surface: pygame.Surface):
        if not self.visible:
            return
        self.surface.fill(self.bg_color)
        self.render()
        target_surface.blit(self.surface, self.rect.topleft)

    def render(self):
        """Override in subclasses to draw panel content onto self.surface."""
        pass
