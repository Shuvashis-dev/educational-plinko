"""History panel — recent drop results and running P&L mini-chart."""

import pygame
from typing import List
from ui.panel import Panel
from engine.game_state import DropResult


class HistoryPanel(Panel):
    """Shows recent drop results and a mini profit/loss chart."""

    def __init__(self, rect: pygame.Rect):
        super().__init__(rect, bg_color=(15, 15, 30))
        self.results: List[DropResult] = []
        self.max_display = 15
        self.pl_history: List[float] = []  # cumulative P&L over time

    def add_result(self, result: DropResult):
        self.results.append(result)
        if len(self.results) > 100:
            self.results = self.results[-100:]

        # Track cumulative P&L
        prev = self.pl_history[-1] if self.pl_history else 0.0
        self.pl_history.append(prev + result.profit)
        if len(self.pl_history) > 200:
            self.pl_history = self.pl_history[-200:]

    def reset(self):
        self.results.clear()
        self.pl_history.clear()

    def render(self):
        x = 8
        y = 5

        title_font = pygame.font.SysFont("consolas", 11, bold=True)
        font = pygame.font.SysFont("consolas", 10)

        # --- Recent Results ---
        self.surface.blit(title_font.render("RECENT DROPS", True, (200, 220, 255)), (x, y))
        y += 18

        recent = self.results[-self.max_display:]
        for result in reversed(recent):
            mult = result.multiplier
            profit = result.profit

            # Color based on outcome
            if mult >= 5:
                color = (212, 175, 55)   # Gold for big wins
            elif mult >= 1.0:
                color = (46, 204, 113)   # Green for wins
            else:
                color = (231, 76, 60)    # Red for losses

            sign = "+" if profit >= 0 else ""
            text = f"{mult:>6.1f}x  {sign}${profit:.2f}"
            self.surface.blit(font.render(text, True, color), (x, y))
            y += 15

        # --- Mini P&L Chart ---
        chart_top = self.rect.height - 85
        pygame.draw.line(self.surface, (40, 50, 80), (x, chart_top - 5), (self.rect.width - x, chart_top - 5))
        self.surface.blit(title_font.render("PROFIT / LOSS", True, (200, 220, 255)), (x, chart_top))

        if len(self.pl_history) < 2:
            return

        chart_y = chart_top + 18
        chart_h = 55
        chart_w = self.rect.width - 2 * x

        # Scale P&L to chart height
        min_pl = min(self.pl_history)
        max_pl = max(self.pl_history)
        pl_range = max_pl - min_pl if max_pl != min_pl else 1.0

        # Draw zero line
        if min_pl < 0 < max_pl:
            zero_y = chart_y + chart_h - ((0 - min_pl) / pl_range) * chart_h
            pygame.draw.line(self.surface, (60, 60, 80),
                             (x, int(zero_y)), (x + chart_w, int(zero_y)), 1)

        # Draw P&L line
        points = []
        n = len(self.pl_history)
        for i, pl in enumerate(self.pl_history):
            px = x + (i / max(1, n - 1)) * chart_w
            py = chart_y + chart_h - ((pl - min_pl) / pl_range) * chart_h
            points.append((int(px), int(py)))

        if len(points) > 1:
            # Color: green if currently positive, red if negative
            line_color = (46, 204, 113) if self.pl_history[-1] >= 0 else (231, 76, 60)
            pygame.draw.lines(self.surface, line_color, False, points, 2)

        # Current P&L value
        current_pl = self.pl_history[-1]
        pl_color = (46, 204, 113) if current_pl >= 0 else (231, 76, 60)
        sign = "+" if current_pl >= 0 else ""
        pl_text = font.render(f"{sign}${current_pl:.2f}", True, pl_color)
        self.surface.blit(pl_text, (x + chart_w - 60, chart_top))
