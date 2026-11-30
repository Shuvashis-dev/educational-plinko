"""Educational Plinko — Main entry point."""

import sys
import os
import pygame
import pygame_gui
import numpy as np

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine.plinko_math import simulate_drop
from engine.game_state import GameState
from engine.ball import BallState
from ui.game_board import GameBoard
from ui.controls import ControlsPanel
from ui.distribution_chart import DistributionChart
from ui.stats_panel import StatsPanel
from ui.history_panel import HistoryPanel


# --- Constants ---
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 800
FPS = 60
BG_COLOR = (10, 10, 20)

# Layout rects
BOARD_RECT = pygame.Rect(0, 0, 820, 800)
CONTROLS_RECT = pygame.Rect(820, 0, 230, 520)
STATS_RECT = pygame.Rect(1050, 0, 350, 440)
DIST_RECT = pygame.Rect(820, 520, 280, 280)
HISTORY_RECT = pygame.Rect(1100, 440, 300, 360)


class PlinkoApp:
    """Main application — orchestrates game loop, UI, and engine."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Educational Plinko — The Math Behind the Game")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        # pygame_gui manager
        theme_path = os.path.join(os.path.dirname(__file__), "assets", "theme.json")
        self.ui_manager = pygame_gui.UIManager(
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            theme_path=theme_path if os.path.exists(theme_path) else None
        )

        # Game state
        self.game = GameState(starting_balance=5000.0)

        # UI Panels
        self.board = GameBoard(BOARD_RECT, n_rows=self.game.n_rows)
        self.board.multipliers = self.game.multipliers

        self.controls = ControlsPanel(CONTROLS_RECT, self.ui_manager)
        self.controls.on_drop = self._handle_drop
        self.controls.on_auto_drop = self._handle_auto_drop
        self.controls.on_reset = self._handle_reset
        self.controls.on_settings_changed = self._handle_settings_changed

        self.stats_panel = StatsPanel(STATS_RECT, self.game)
        self.dist_chart = DistributionChart(DIST_RECT)
        self.dist_chart.set_config(self.game.n_rows, self.game.bias)
        self.history = HistoryPanel(HISTORY_RECT)

        # Ball tracking for payout processing
        self.pending_balls = []  # (ball, bet_deducted) pairs
        self.ball_counter = 0

        # Balance display font
        self.balance_font = pygame.font.SysFont("consolas", 22, bold=True)
        self.title_font = pygame.font.SysFont("consolas", 14, bold=True)

    def run(self):
        """Main game loop."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self._handle_events()
            self._update(dt)
            self._draw()
        pygame.quit()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            # Keyboard shortcuts
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self._handle_drop()
                elif event.key == pygame.K_r:
                    self._handle_reset()
                elif event.key == pygame.K_p:
                    self.board.show_probabilities = not self.board.show_probabilities
                elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                    # Increase speed
                    current = self.controls.speed_slider.get_current_value()
                    self.controls.speed_slider.set_current_value(min(50, current + 5))
                elif event.key == pygame.K_MINUS:
                    current = self.controls.speed_slider.get_current_value()
                    self.controls.speed_slider.set_current_value(max(5, current - 5))

            # pygame_gui events
            self.ui_manager.process_events(event)

            # Controls panel events
            if self.controls.process_event(event):
                # Check if probability toggle was pressed
                if (event.type == pygame_gui.UI_BUTTON_PRESSED and
                        event.ui_element == self.controls.prob_button):
                    self.board.show_probabilities = not self.board.show_probabilities

    def _update(self, dt: float):
        self.ui_manager.update(dt)
        self.board.update(dt)

        # Check for balls that just landed — process payouts
        for ball in self.board.balls:
            if ball.state == BallState.LANDED and ball.landing_timer < dt * 2:
                # This ball just landed this frame
                self._process_landing(ball)

    def _draw(self):
        self.screen.fill(BG_COLOR)

        # Draw panels
        self.board.draw(self.screen)
        self.stats_panel.draw(self.screen)
        self.dist_chart.draw(self.screen)
        self.history.draw(self.screen)

        # Draw pygame_gui
        self.ui_manager.draw_ui(self.screen)

        # Draw balance overlay (bottom-left of board)
        balance_text = self.balance_font.render(f"${self.game.balance:.2f}", True, (255, 255, 255))
        self.screen.blit(balance_text, (20, WINDOW_HEIGHT - 40))

        # Title
        title = self.title_font.render("EDUCATIONAL PLINKO", True, (100, 150, 220))
        self.screen.blit(title, (BOARD_RECT.width // 2 - 80, 5))

        pygame.display.flip()

    # --- Game Actions ---

    def _handle_drop(self):
        """Drop ball(s) based on current settings."""
        n_balls = self.controls.current_balls
        bet = self.controls.current_bet
        speed = self.controls.current_speed

        for _ in range(n_balls):
            if not self.game.can_bet(bet):
                break

            # Update game state from controls
            self._sync_settings()

            # Simulate the drop (pre-calculate path)
            slot_index, path = simulate_drop(self.game.n_rows, self.game.bias)

            # Deduct bet immediately to prevent over-betting
            self.game.balance -= bet

            # Spawn animated ball
            self.ball_counter += 1
            ball = self.board.spawn_ball(path, speed_mult=speed, ball_id=self.ball_counter)

            # Track for payout processing
            self.pending_balls.append((ball.ball_id, slot_index, path, bet))

    def _handle_auto_drop(self):
        """Quick batch — drop 100 balls rapidly."""
        speed = max(self.controls.current_speed, 3.0)  # Force faster for batch
        bet = self.controls.current_bet
        self._sync_settings()

        for _ in range(100):
            if not self.game.can_bet(bet):
                break

            slot_index, path = simulate_drop(self.game.n_rows, self.game.bias)
            self.game.balance -= bet
            self.ball_counter += 1
            ball = self.board.spawn_ball(path, speed_mult=speed, ball_id=self.ball_counter)
            self.pending_balls.append((ball.ball_id, slot_index, path, bet))

    def _handle_reset(self):
        """Reset everything."""
        self.game.reset()
        self.board.balls.clear()
        self.pending_balls.clear()
        self.dist_chart.reset()
        self.history.reset()

    def _handle_settings_changed(self):
        """Update game state when controls change."""
        self._sync_settings()
        self.board.set_rows(self.game.n_rows)
        self.board.multipliers = self.game.multipliers
        self.board.bias = self.game.bias
        self.dist_chart.set_config(self.game.n_rows, self.game.bias)

    def _sync_settings(self):
        """Sync control values into game state."""
        self.game.n_rows = self.controls.current_rows
        self.game.risk = self.controls.current_risk
        self.game.bias = self.controls.current_bias
        self.game.bet_amount = self.controls.current_bet

    def _process_landing(self, ball):
        """Process payout when a ball lands."""
        # Find matching pending ball
        for i, (bid, slot_index, path, bet) in enumerate(self.pending_balls):
            if bid == ball.ball_id:
                # Bet was already deducted; now process payout via game state
                self.game.bet_amount = bet
                # Add bet back temporarily so place_bet can deduct it (it deducts + adds payout)
                self.game.balance += bet
                result = self.game.place_bet(slot_index, path)
                self.dist_chart.record_landing(slot_index)
                self.history.add_result(result)
                self.pending_balls.pop(i)
                break


def main():
    app = PlinkoApp()
    app.run()


if __name__ == "__main__":
    main()
