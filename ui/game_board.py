"""Game board panel — renders pegs, slots, balls, and probability annotations."""

import pygame
import numpy as np
from typing import List, Tuple, Optional
from ui.panel import Panel
from engine.ball import Ball, BallState
from engine.plinko_math import get_peg_probability


class GameBoard(Panel):
    """Renders the Plinko board: pegs, multiplier slots, animated balls."""

    def __init__(self, rect: pygame.Rect, n_rows: int = 16):
        super().__init__(rect, bg_color=(10, 10, 20))
        self.n_rows = n_rows
        self.balls: List[Ball] = []
        self.show_probabilities = False
        self.bias = 0.5
        self.multipliers: List[float] = []
        self.last_landed_slot: Optional[int] = None
        self.slot_flash_timer = 0.0
        self.peg_flash_timers: dict = {}  # (row, col) -> timer remaining

        # Layout constants
        self.peg_radius = 4
        self.top_margin = 40
        self.bottom_margin = 60
        self.side_margin = 30

        # Compute geometry
        self._compute_layout()

    def set_rows(self, n_rows: int):
        self.n_rows = n_rows
        self._compute_layout()

    def _compute_layout(self):
        """Calculate peg positions and slot positions based on current n_rows."""
        board_w = self.rect.width - 2 * self.side_margin
        board_h = self.rect.height - self.top_margin - self.bottom_margin

        n_slots = self.n_rows + 1
        row_spacing = board_h / (self.n_rows + 1)
        col_spacing = board_w / (self.n_rows + 2)

        # Peg positions: peg_positions[row][col] = (x, y)
        self.peg_positions: List[List[Tuple[float, float]]] = []
        for row in range(self.n_rows):
            row_pegs = []
            n_pegs_in_row = row + 2  # row 0 has 2 pegs, row 1 has 3, etc.
            row_width = (n_pegs_in_row - 1) * col_spacing
            start_x = self.side_margin + (board_w - row_width) / 2
            y = self.top_margin + (row + 1) * row_spacing

            for col in range(n_pegs_in_row):
                x = start_x + col * col_spacing
                row_pegs.append((x, y))
            self.peg_positions.append(row_pegs)

        # Slot positions (bottom)
        self.slot_positions: List[Tuple[float, float]] = []
        self.slot_rects: List[pygame.Rect] = []
        slot_width = board_w / n_slots
        slot_y = self.rect.height - self.bottom_margin + 5

        for i in range(n_slots):
            x = self.side_margin + i * slot_width + slot_width / 2
            self.slot_positions.append((x, slot_y))
            slot_rect = pygame.Rect(
                self.side_margin + i * slot_width + 2,
                slot_y - 15,
                slot_width - 4,
                35
            )
            self.slot_rects.append(slot_rect)

        # Drop start position (top center)
        self.drop_start = (self.rect.width / 2, self.top_margin - 10)

    def spawn_ball(self, path: List[int], speed_mult: float = 1.0, ball_id: int = 0) -> Ball:
        """Create and add a new animated ball with the given path."""
        ball = Ball(
            path=path,
            peg_positions=self.peg_positions,
            slot_positions=self.slot_positions,
            start_x=self.drop_start[0],
            start_y=self.drop_start[1],
            ball_id=ball_id,
            speed_mult=speed_mult,
        )
        self.balls.append(ball)
        return ball

    def update(self, dt: float):
        """Update all active balls and effects."""
        for ball in self.balls:
            ball.update(dt)

        # Track newly landed balls
        for ball in self.balls:
            if ball.state == BallState.LANDED and ball.landing_timer < dt * 2:
                self.last_landed_slot = ball.slot_index
                self.slot_flash_timer = 0.5

        # Track peg hits — flash pegs when balls bounce off them
        for ball in self.balls:
            if ball.hit_peg and ball.current_segment < len(self.peg_positions):
                row = ball.current_segment
                # Determine which column based on path so far
                col = sum(ball.path[:row + 1])
                if row < len(self.peg_positions) and col < len(self.peg_positions[row]):
                    self.peg_flash_timers[(row, col)] = 0.15

        # Remove done balls
        self.balls = [b for b in self.balls if b.is_active]

        # Decay timers
        if self.slot_flash_timer > 0:
            self.slot_flash_timer -= dt
        expired = []
        for key, timer in self.peg_flash_timers.items():
            self.peg_flash_timers[key] = timer - dt
            if self.peg_flash_timers[key] <= 0:
                expired.append(key)
        for key in expired:
            del self.peg_flash_timers[key]

    def render(self):
        """Draw the full game board."""
        self._draw_pegs()
        self._draw_slots()
        self._draw_balls()

    def _draw_pegs(self):
        """Draw all pegs with optional probability annotations."""
        for row_idx, row_pegs in enumerate(self.peg_positions):
            for col_idx, (px, py) in enumerate(row_pegs):
                # Check if this peg is flashing (recently hit)
                flash = self.peg_flash_timers.get((row_idx, col_idx), 0)

                if flash > 0:
                    # Bright flash when ball hits
                    intensity = flash / 0.15
                    glow_r = self.peg_radius + 4 + int(3 * intensity)
                    glow_color = (
                        int(100 + 155 * intensity),
                        int(150 + 105 * intensity),
                        int(200 + 55 * intensity),
                    )
                    pygame.draw.circle(self.surface, glow_color, (int(px), int(py)), glow_r)
                    pygame.draw.circle(self.surface, (255, 255, 255), (int(px), int(py)), self.peg_radius + 1)
                else:
                    # Normal peg
                    pygame.draw.circle(self.surface, (60, 80, 120), (int(px), int(py)), self.peg_radius + 2)
                    pygame.draw.circle(self.surface, (200, 220, 255), (int(px), int(py)), self.peg_radius)

                # Probability annotation
                if self.show_probabilities and row_idx % 3 == 0:
                    prob = get_peg_probability(row_idx + 1, col_idx, self.bias)
                    if prob > 0.01:
                        font = pygame.font.SysFont("consolas", 9)
                        text = font.render(f"{prob:.1%}", True, (150, 200, 255))
                        self.surface.blit(text, (int(px) - 15, int(py) - 14))

    def _draw_slots(self):
        """Draw multiplier slots at the bottom with color coding."""
        if not self.multipliers:
            return

        font = pygame.font.SysFont("consolas", 11, bold=True)

        for i, (rect, mult) in enumerate(zip(self.slot_rects, self.multipliers)):
            # Color based on multiplier value
            color = self._get_slot_color(mult)

            # Flash effect on last landed slot
            if i == self.last_landed_slot and self.slot_flash_timer > 0:
                flash_intensity = self.slot_flash_timer / 0.5
                color = (
                    min(255, int(color[0] + 100 * flash_intensity)),
                    min(255, int(color[1] + 100 * flash_intensity)),
                    min(255, int(color[2] + 100 * flash_intensity)),
                )

            pygame.draw.rect(self.surface, color, rect, border_radius=3)
            pygame.draw.rect(self.surface, (255, 255, 255, 50), rect, 1, border_radius=3)

            # Multiplier text
            text = font.render(f"{mult}x", True, (255, 255, 255))
            text_rect = text.get_rect(center=rect.center)
            self.surface.blit(text, text_rect)

    def _draw_balls(self):
        """Draw all active balls."""
        for ball in self.balls:
            ball.draw(self.surface)

    def _get_slot_color(self, multiplier: float) -> Tuple[int, int, int]:
        """Color-code slots: red=loss, yellow=break-even, green=profit, gold=big win."""
        if multiplier >= 10:
            return (212, 175, 55)   # Gold
        elif multiplier >= 2:
            return (46, 204, 113)   # Green
        elif multiplier >= 1.0:
            return (241, 196, 15)   # Yellow
        elif multiplier >= 0.5:
            return (231, 76, 60)    # Red
        else:
            return (192, 57, 43)    # Dark red
