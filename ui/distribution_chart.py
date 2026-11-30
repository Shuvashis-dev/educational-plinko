"""Distribution chart — histogram of actual landings + theoretical binomial overlay."""

import pygame
import numpy as np
from ui.panel import Panel
from engine.plinko_math import calculate_slot_probabilities


class DistributionChart(Panel):
    """Bar chart showing actual vs theoretical slot distribution."""

    def __init__(self, rect: pygame.Rect):
        super().__init__(rect, bg_color=(15, 15, 30))
        self.actual_counts = np.zeros(17)  # max slots
        self.n_rows = 16
        self.bias = 0.5
        self.total_drops = 0

    def set_config(self, n_rows: int, bias: float):
        self.n_rows = n_rows
        self.bias = bias

    def record_landing(self, slot_index: int):
        if 0 <= slot_index < len(self.actual_counts):
            self.actual_counts[slot_index] += 1
            self.total_drops += 1

    def reset(self):
        self.actual_counts = np.zeros(17)
        self.total_drops = 0

    def render(self):
        n_slots = self.n_rows + 1
        if self.total_drops == 0 and True:
            # Draw placeholder text
            font = pygame.font.SysFont("consolas", 12)
            text = font.render("Distribution (drop balls to see data)", True, (100, 120, 150))
            self.surface.blit(text, (10, 10))
            self._draw_theoretical_only(n_slots)
            return

        margin_x = 15
        margin_top = 30
        margin_bottom = 25
        chart_w = self.rect.width - 2 * margin_x
        chart_h = self.rect.height - margin_top - margin_bottom

        bar_width = chart_w / n_slots - 2

        # Title
        font = pygame.font.SysFont("consolas", 11, bold=True)
        title = font.render("DISTRIBUTION", True, (200, 220, 255))
        self.surface.blit(title, (margin_x, 5))

        # Get theoretical probabilities
        theoretical = calculate_slot_probabilities(self.n_rows, self.bias)

        # Normalize actual to proportions
        actual_props = np.zeros(n_slots)
        if self.total_drops > 0:
            actual_props = self.actual_counts[:n_slots] / self.total_drops

        # Find max for scaling
        max_val = max(theoretical.max(), actual_props.max()) if self.total_drops > 0 else theoretical.max()
        if max_val == 0:
            max_val = 1

        small_font = pygame.font.SysFont("consolas", 9)

        for i in range(n_slots):
            x = margin_x + i * (chart_w / n_slots) + 1
            # Actual bar (filled)
            if self.total_drops > 0:
                bar_h = (actual_props[i] / max_val) * chart_h
                bar_rect = pygame.Rect(int(x), int(margin_top + chart_h - bar_h), int(bar_width), int(bar_h))
                color = (241, 196, 15) if actual_props[i] > 0 else (50, 50, 70)
                pygame.draw.rect(self.surface, color, bar_rect, border_radius=2)

            # Theoretical line marker
            theo_y = margin_top + chart_h - (theoretical[i] / max_val) * chart_h
            pygame.draw.circle(self.surface, (231, 76, 60), (int(x + bar_width / 2), int(theo_y)), 3)

            # Connect theoretical points
            if i > 0:
                prev_x = margin_x + (i - 1) * (chart_w / n_slots) + 1 + bar_width / 2
                prev_y = margin_top + chart_h - (theoretical[i - 1] / max_val) * chart_h
                pygame.draw.line(self.surface, (231, 76, 60),
                                 (int(prev_x), int(prev_y)),
                                 (int(x + bar_width / 2), int(theo_y)), 2)

        # Legend
        legend_y = self.rect.height - 18
        pygame.draw.rect(self.surface, (241, 196, 15), pygame.Rect(margin_x, legend_y, 10, 10))
        self.surface.blit(small_font.render("Actual", True, (200, 200, 200)), (margin_x + 14, legend_y))
        pygame.draw.circle(self.surface, (231, 76, 60), (margin_x + 80, legend_y + 5), 4)
        self.surface.blit(small_font.render("Theoretical", True, (200, 200, 200)), (margin_x + 88, legend_y))

        # Drop count
        count_text = small_font.render(f"n={self.total_drops}", True, (150, 150, 180))
        self.surface.blit(count_text, (self.rect.width - 60, 5))

    def _draw_theoretical_only(self, n_slots):
        """Draw just the theoretical curve when no data yet."""
        margin_x = 15
        margin_top = 30
        chart_w = self.rect.width - 2 * margin_x
        chart_h = self.rect.height - margin_top - 25

        theoretical = calculate_slot_probabilities(self.n_rows, self.bias)
        max_val = theoretical.max()
        if max_val == 0:
            return

        bar_width = chart_w / n_slots - 2
        points = []

        for i in range(n_slots):
            x = margin_x + i * (chart_w / n_slots) + 1 + bar_width / 2
            y = margin_top + chart_h - (theoretical[i] / max_val) * chart_h
            points.append((int(x), int(y)))

        if len(points) > 1:
            pygame.draw.lines(self.surface, (80, 100, 140), False, points, 2)
            for p in points:
                pygame.draw.circle(self.surface, (100, 130, 180), p, 3)
