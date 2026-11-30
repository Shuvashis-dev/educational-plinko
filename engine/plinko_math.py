"""Plinko math engine — binomial distribution, EV, house edge, simulation."""

import numpy as np
from math import comb
from typing import Tuple


def calculate_slot_probabilities(n_rows: int, bias: float = 0.5) -> np.ndarray:
    """Calculate probability of landing in each slot using binomial PMF.

    Args:
        n_rows: Number of peg rows (ball hits n_rows pegs).
        bias: Probability of going RIGHT at each peg (0.5 = fair).

    Returns:
        Array of length (n_rows + 1) with probabilities for each slot.
    """
    n_slots = n_rows + 1
    probs = np.array([
        comb(n_rows, k) * (bias ** k) * ((1 - bias) ** (n_rows - k))
        for k in range(n_slots)
    ])
    return probs


def calculate_ev(probabilities: np.ndarray, multipliers: np.ndarray) -> float:
    """Calculate expected value (return per $1 bet).

    EV = sum(P(k) * M(k)) for all slots k.
    A fair game has EV = 1.0. Gambling Plinko has EV < 1.0.
    """
    return float(np.dot(probabilities, multipliers))


def calculate_house_edge(ev: float) -> float:
    """House edge as a percentage. Positive = house wins long-term."""
    return (1.0 - ev) * 100.0


def simulate_drop(n_rows: int, bias: float = 0.5) -> Tuple[int, list]:
    """Simulate a single ball drop, returning slot index AND the path.

    Returns:
        (slot_index, path) where path is list of 0 (left) or 1 (right) for each row.
    """
    path = [1 if np.random.random() < bias else 0 for _ in range(n_rows)]
    slot_index = sum(path)
    return slot_index, path


def simulate_batch(n_rows: int, n_balls: int, bias: float = 0.5) -> np.ndarray:
    """Fast batch simulation — returns array of slot indices (no paths stored).

    Uses numpy vectorized random for speed.
    """
    # Each ball makes n_rows Bernoulli trials; slot = number of rights
    trials = np.random.random((n_balls, n_rows)) < bias
    slots = trials.sum(axis=1).astype(int)
    return slots

                                     
def get_peg_probability(row: int, position: int, bias: float = 0.5) -> float:
    """Probability of a ball reaching a specific peg position.

    At row r, position p (0-indexed from left), the probability is:
    P = C(r, p) * bias^p * (1-bias)^(r-p)
    """                                                                                                                                 
    if position < 0 or position > row:
        return 0.0
    return comb(row, position) * (bias ** position) * ((1 - bias) ** (row - position))


def calculate_variance(n_rows: int, bias: float = 0.5) -> float:
    """Variance of landing position: Var = n * p * (1-p)."""
    return n_rows * bias * (1 - bias)


def calculate_std_dev(n_rows: int, bias: float = 0.5) -> float:
    """Standard deviation of landing position."""
    return np.sqrt(calculate_variance(n_rows, bias))
                                                                                                                                                      