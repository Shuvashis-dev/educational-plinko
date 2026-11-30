"""Stats panel — real-time EV, house edge, session statistics, educational insights."""

import pygame
from ui.panel import Panel
from engine.game_state import GameState


class StatsPanel(Panel):
    """Displays mathematical insights and session statistics."""

    def __init__(self, rect: pygame.Rect, game_state: GameState):
        super().__init__(rect, bg_color=(15, 15, 30))
        self.game = game_state

    def render(self):
        x = 12
        y = 8
        line_h = 18

        # Fonts
        title_font = pygame.font.SysFont("consolas", 12, bold=True)
        font = pygame.font.SysFont("consolas", 11)
        small_font = pygame.font.SysFont("consolas", 10)

        # --- MATHEMATICAL ANALYSIS ---
        self.surface.blit(title_font.render("MATHEMATICAL ANALYSIS", True, (200, 220, 255)), (x, y))
        y += line_h + 4

        # Expected Value
        ev = self.game.expected_value
        ev_color = (46, 204, 113) if ev >= 1.0 else (231, 76, 60)
        self.surface.blit(font.render(f"Expected Value: {ev:.4f}", True, ev_color), (x, y))
        y += line_h

        # House Edge
        he = self.game.house_edge
        he_color = (231, 76, 60) if he > 0 else (46, 204, 113)
        self.surface.blit(font.render(f"House Edge: {he:.2f}%", True, he_color), (x, y))
        y += line_h

        # EV explanation
        bet = self.game.bet_amount
        expected_return = bet * ev
        expected_loss = bet - expected_return
        self.surface.blit(small_font.render(
            f"Per ${bet:.0f} bet → expect ${expected_return:.2f} back",
            True, (150, 160, 180)
        ), (x, y))
        y += line_h
        self.surface.blit(small_font.render(
            f"Expected loss per bet: ${expected_loss:.4f}",
            True, (180, 100, 100)
        ), (x, y))
        y += line_h + 8

        # --- SESSION STATS ---
        pygame.draw.line(self.surface, (40, 50, 80), (x, y), (self.rect.width - x, y))
        y += 6
        self.surface.blit(title_font.render("SESSION STATISTICS", True, (200, 220, 255)), (x, y))
        y += line_h + 4

        stats = self.game.stats
        self.surface.blit(font.render(f"Total Drops: {stats.total_drops}", True, (200, 200, 220)), (x, y))
        y += line_h
        self.surface.blit(font.render(f"Total Wagered: ${stats.total_wagered:.2f}", True, (200, 200, 220)), (x, y))
        y += line_h

        net = stats.net_profit
        net_color = (46, 204, 113) if net >= 0 else (231, 76, 60)
        net_sign = "+" if net >= 0 else ""
        self.surface.blit(font.render(f"Net P&L: {net_sign}${net:.2f}", True, net_color), (x, y))
        y += line_h

        self.surface.blit(font.render(f"Win Rate: {stats.win_rate:.1f}%", True, (200, 200, 220)), (x, y))
        y += line_h

        actual_rtp = stats.actual_rtp
        rtp_color = (46, 204, 113) if actual_rtp >= 1.0 else (241, 196, 15) if actual_rtp >= 0.95 else (231, 76, 60)
        self.surface.blit(font.render(f"Actual RTP: {actual_rtp:.4f}", True, rtp_color), (x, y))
        y += line_h + 8

        # --- STREAKS ---
        pygame.draw.line(self.surface, (40, 50, 80), (x, y), (self.rect.width - x, y))
        y += 6
        self.surface.blit(font.render(f"Current Streak: {stats.current_streak}", True, (200, 200, 220)), (x, y))
        y += line_h
        self.surface.blit(font.render(f"Best Win Streak: {stats.longest_win_streak}", True, (46, 204, 113)), (x, y))
        y += line_h
        self.surface.blit(font.render(f"Worst Loss Streak: {stats.longest_loss_streak}", True, (231, 76, 60)), (x, y))
        y += line_h + 8

        # --- INSIGHT ---
        pygame.draw.line(self.surface, (40, 50, 80), (x, y), (self.rect.width - x, y))
        y += 6
        self.surface.blit(title_font.render("WHY YOU LOSE", True, (255, 150, 150)), (x, y))
        y += line_h + 2

        insights = self._get_insights()
        for line in insights:
            self.surface.blit(small_font.render(line, True, (170, 180, 200)), (x, y))
            y += line_h - 3

    def _get_insights(self) -> list:
        """Generate contextual educational insights based on current state."""
        ev = self.game.expected_value
        he = self.game.house_edge
        drops = self.game.stats.total_drops

        insights = []
        insights.append(f"EV={ev:.3f} means for every $1 bet,")
        insights.append(f"you get back ${ev:.3f} on average.")
        insights.append(f"")

        if drops == 0:
            insights.append("Drop some balls to see the")
            insights.append("math in action!")
        elif drops < 50:
            insights.append("Short-term luck can deceive.")
            insights.append("Keep playing — the math always")
            insights.append("wins with enough drops.")
        elif drops < 200:
            insights.append("Notice the distribution forming?")
            insights.append("It's converging to the binomial")
            insights.append("curve (Law of Large Numbers).")
        else:
            actual_rtp = self.game.stats.actual_rtp
            deviation = abs(actual_rtp - ev)
            insights.append(f"After {drops} drops, your actual")
            insights.append(f"RTP ({actual_rtp:.3f}) is converging")
            insights.append(f"to theoretical ({ev:.3f}).")
            if deviation < 0.02:
                insights.append("The math is inevitable.")

        return insights
