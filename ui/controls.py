"""Controls panel — pygame_gui-based controls for bet, rows, risk, speed."""

import pygame
import pygame_gui
from pygame_gui.elements import (
    UIButton, UIHorizontalSlider, UIDropDownMenu,
    UITextEntryLine, UILabel
)
from typing import Optional, Callable


class ControlsPanel:
    """Manages all game controls using pygame_gui."""

    def __init__(self, rect: pygame.Rect, manager: pygame_gui.UIManager):
        self.rect = rect
        self.manager = manager
        self.on_drop: Optional[Callable] = None
        self.on_auto_drop: Optional[Callable] = None
        self.on_reset: Optional[Callable] = None
        self.on_settings_changed: Optional[Callable] = None

        self._build_ui()

    def _build_ui(self):
        """Create all UI elements."""
        x = self.rect.x + 15
        w = self.rect.width - 30
        y = self.rect.y + 15

        # --- Rows ---
        self.rows_label = UILabel(
            relative_rect=pygame.Rect(x, y, w, 20),
            text="Rows: 16",
            manager=self.manager,
        )
        y += 25
        self.rows_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(x, y, w, 25),
            start_value=16, value_range=(8, 16),
            manager=self.manager,
        )
        y += 40

        # --- Balls at once ---
        self.balls_label = UILabel(
            relative_rect=pygame.Rect(x, y, w, 20),
            text="Balls at Once: 1",
            manager=self.manager,
        )
        y += 25
        self.balls_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(x, y, w, 25),
            start_value=1, value_range=(1, 50),
            manager=self.manager,
        )
        y += 40

        # --- Center Bias ---
        self.bias_label = UILabel(
            relative_rect=pygame.Rect(x, y, w, 20),
            text="Center Bias: 0.50",
            manager=self.manager,
        )
        y += 25
        self.bias_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(x, y, w, 25),
            start_value=50, value_range=(30, 70),
            manager=self.manager,
        )
        y += 40

        # --- Risk Level ---
        self.risk_label = UILabel(
            relative_rect=pygame.Rect(x, y, w, 20),
            text="Risk Level:",
            manager=self.manager,
        )
        y += 25
        self.risk_dropdown = UIDropDownMenu(
            options_list=["Low", "Medium", "High"],
            starting_option="Medium",
            relative_rect=pygame.Rect(x, y, w, 30),
            manager=self.manager,
        )
        y += 45

        # --- Bet Amount ---
        self.bet_label = UILabel(
            relative_rect=pygame.Rect(x, y, w, 20),
            text="Bet Amount:",
            manager=self.manager,
        )
        y += 25
        self.bet_input = UITextEntryLine(
            relative_rect=pygame.Rect(x, y, w, 30),
            manager=self.manager,
        )
        self.bet_input.set_text("10.00")
        y += 45

        # --- Speed ---
        self.speed_label = UILabel(
            relative_rect=pygame.Rect(x, y, w, 20),
            text="Speed: 1.0x",
            manager=self.manager,
        )
        y += 25
        self.speed_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(x, y, w, 25),
            start_value=10, value_range=(5, 50),
            manager=self.manager,
        )
        y += 45

        # --- Buttons ---
        self.drop_button = UIButton(
            relative_rect=pygame.Rect(x, y, w, 45),
            text="BET",
            manager=self.manager,
            object_id=pygame_gui.core.ObjectID("#drop_button"),
        )
        y += 55

        self.auto_button = UIButton(
            relative_rect=pygame.Rect(x, y, w, 35),
            text="Auto-drop 100",
            manager=self.manager,
        )
        y += 45

        self.reset_button = UIButton(
            relative_rect=pygame.Rect(x, y, w, 30),
            text="Reset",
            manager=self.manager,
        )
        y += 45

        # --- Show Probabilities Toggle ---
        self.prob_button = UIButton(
            relative_rect=pygame.Rect(x, y, w, 30),
            text="Show Probabilities",
            manager=self.manager,
        )

    def process_event(self, event: pygame.event.Event) -> bool:
        """Process UI events, return True if a game action was triggered."""
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.drop_button:
                if self.on_drop:
                    self.on_drop()
                return True
            elif event.ui_element == self.auto_button:
                if self.on_auto_drop:
                    self.on_auto_drop()
                return True
            elif event.ui_element == self.reset_button:
                if self.on_reset:
                    self.on_reset()
                return True
            elif event.ui_element == self.prob_button:
                return True  # Handled in main

        if event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            if event.ui_element == self.rows_slider:
                val = int(self.rows_slider.get_current_value())
                # Snap to valid values (8, 12, 16)
                valid = [8, 12, 16]
                val = min(valid, key=lambda v: abs(v - val))
                self.rows_label.set_text(f"Rows: {val}")
            elif event.ui_element == self.balls_slider:
                val = int(self.balls_slider.get_current_value())
                self.balls_label.set_text(f"Balls at Once: {val}")
            elif event.ui_element == self.bias_slider:
                val = self.bias_slider.get_current_value() / 100.0
                self.bias_label.set_text(f"Center Bias: {val:.2f}")
            elif event.ui_element == self.speed_slider:
                val = self.speed_slider.get_current_value() / 10.0
                self.speed_label.set_text(f"Speed: {val:.1f}x")
            if self.on_settings_changed:
                self.on_settings_changed()
            return True

        if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if self.on_settings_changed:
                self.on_settings_changed()
            return True

        return False

    @property
    def current_rows(self) -> int:
        val = int(self.rows_slider.get_current_value())
        valid = [8, 12, 16]
        return min(valid, key=lambda v: abs(v - val))

    @property
    def current_balls(self) -> int:
        return max(1, int(self.balls_slider.get_current_value()))

    @property
    def current_bias(self) -> float:
        return self.bias_slider.get_current_value() / 100.0

    @property
    def current_risk(self) -> str:
        opt = self.risk_dropdown.selected_option
        # Handle both str and tuple returns across pygame-gui versions
        if isinstance(opt, (list, tuple)):
            return opt[0].lower()
        return str(opt).lower()

    @property
    def current_bet(self) -> float:
        try:
            return max(0.0, float(self.bet_input.get_text()))
        except ValueError:
            return 0.0

    @property
    def current_speed(self) -> float:
        return self.speed_slider.get_current_value() / 10.0
