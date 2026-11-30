"""Game state — balance, betting, session stats, multiplier presets."""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from engine.plinko_math import calculate_slot_probabilities, calculate_ev, calculate_house_edge


# Multiplier presets: [rows][risk] -> list of multipliers (symmetric, left-to-right)
MULTIPLIER_PRESETS: Dict[int, Dict[str, List[float]]] = {
    8: {
        "low":    [5.6, 2.1, 1.1, 1.0, 0.5, 1.0, 1.1, 2.1, 5.6],
        "medium": [13, 3, 1.3, 0.7, 0.4, 0.7, 1.3, 3, 13],
        "high":   [29, 4, 1.5, 0.3, 0.2, 0.3, 1.5, 4, 29],
    },
    12: {
        "low":    [10, 3, 1.6, 1.4, 1.1, 1.0, 0.5, 1.0, 1.1, 1.4, 1.6, 3, 10],
        "medium": [33, 11, 4, 2, 1.1, 0.6, 0.3, 0.6, 1.1, 2, 4, 11, 33],
        "high":   [170, 24, 8.1, 2, 0.7, 0.2, 0.2, 0.2, 0.7, 2, 8.1, 24, 170],
    },
    16: {
        "low":    [16, 9, 2, 1.4, 1.4, 1.2, 1.1, 1.0, 0.5, 1.0, 1.1, 1.2, 1.4, 1.4, 2, 9, 16],
        "medium": [110, 41, 10, 5, 3, 1.5, 1, 0.5, 0.3, 0.5, 1, 1.5, 3, 5, 10, 41, 110],
        "high":   [1000, 130, 26, 9, 4, 2, 0.2, 0.2, 0.2, 0.2, 0.2, 2, 4, 9, 26, 130, 1000],
    },
}

VALID_ROWS = [8, 12, 16]
RISK_LEVELS = ["low", "medium", "high"]


@dataclass
class DropResult:
    """Result of a single ball drop."""
    slot_index: int
    path: list
    multiplier: float
    bet_amount: float
    payout: float
    profit: float  # payout - bet_amount


@dataclass
class SessionStats:
    """Tracks cumulative session statistics."""
    total_drops: int = 0
    total_wagered: float = 0.0
    total_returned: float = 0.0
    wins: int = 0  # drops where multiplier >= 1.0
    losses: int = 0
    current_streak: int = 0  # positive = win streak, negative = loss streak
    longest_win_streak: int = 0
    longest_loss_streak: int = 0
    results_history: List[DropResult] = field(default_factory=list)
    slot_counts: Dict[int, int] = field(default_factory=dict)

    @property
    def net_profit(self) -> float:
        return self.total_returned - self.total_wagered

    @property
    def win_rate(self) -> float:
        if self.total_drops == 0:
            return 0.0
        return self.wins / self.total_drops * 100.0

    @property
    def actual_rtp(self) -> float:
        """Actual return-to-player from session data."""
        if self.total_wagered == 0:
            return 0.0
        return self.total_returned / self.total_wagered

    def record_drop(self, result: DropResult):
        self.total_drops += 1
        self.total_wagered += result.bet_amount
        self.total_returned += result.payout
        self.results_history.append(result)

        # Track slot distribution
        self.slot_counts[result.slot_index] = self.slot_counts.get(result.slot_index, 0) + 1

        # Win/loss tracking
        if result.multiplier >= 1.0:
            self.wins += 1
            if self.current_streak >= 0:
                self.current_streak += 1
            else:
                self.current_streak = 1
            self.longest_win_streak = max(self.longest_win_streak, self.current_streak)
        else:
            self.losses += 1
            if self.current_streak <= 0:
                self.current_streak -= 1
            else:
                self.current_streak = -1
            self.longest_loss_streak = max(self.longest_loss_streak, abs(self.current_streak))


class GameState:
    """Core game state manager."""

    def __init__(self, starting_balance: float = 5000.0):
        self.balance = starting_balance
        self.starting_balance = starting_balance
        self.n_rows = 16
        self.risk = "medium"
        self.bias = 0.5
        self.bet_amount = 10.0
        self.stats = SessionStats()

    @property
    def multipliers(self) -> List[float]:
        return MULTIPLIER_PRESETS[self.n_rows][self.risk]

    @property
    def probabilities(self) -> np.ndarray:
        return calculate_slot_probabilities(self.n_rows, self.bias)

    @property
    def expected_value(self) -> float:
        return calculate_ev(self.probabilities, np.array(self.multipliers))

    @property
    def house_edge(self) -> float:
        return calculate_house_edge(self.expected_value)

    def can_bet(self, amount: float = None) -> bool:
        amt = amount if amount is not None else self.bet_amount
        return amt > 0 and amt <= self.balance

    def place_bet(self, slot_index: int, path: list) -> DropResult:
        """Process a completed drop: deduct bet, calculate payout, update stats."""
        multiplier = self.multipliers[slot_index]
        payout = self.bet_amount * multiplier
        profit = payout - self.bet_amount

        self.balance -= self.bet_amount
        self.balance += payout

        result = DropResult(
            slot_index=slot_index,
            path=path,
            multiplier=multiplier,
            bet_amount=self.bet_amount,
            payout=payout,
            profit=profit,
        )
        self.stats.record_drop(result)
        return result

    def reset(self):
        """Reset game to initial state."""
        self.balance = self.starting_balance
        self.stats = SessionStats()

    def get_slot_distribution(self) -> np.ndarray:
        """Get normalized distribution of actual landings."""
        n_slots = self.n_rows + 1
        counts = np.zeros(n_slots)
        for slot, count in self.stats.slot_counts.items():
            if 0 <= slot < n_slots:
                counts[slot] = count
        total = counts.sum()
        if total > 0:
            return counts / total
        return counts
