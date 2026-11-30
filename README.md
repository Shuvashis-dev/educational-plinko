# Educational Plinko — The Math Behind the Game

An interactive Plinko simulator that shows *why the house always wins*. Drop balls, watch a real binomial distribution form, and see expected value, house edge, and return-to-player calculated live as you play.

![Educational Plinko gameplay](assets/screenshot.png)

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![pygame](https://img.shields.io/badge/pygame--ce-2.5-green)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

## Features

- **Live probability overlay** — toggle the theoretical binomial curve and watch your actual results converge to it (Law of Large Numbers in action)
- **Real-time math panel** — expected value, house edge, and expected loss per bet, recomputed when settings change
- **Session statistics** — win rate, streaks, actual RTP, net P&L, and a running profit/loss chart
- **Configurable board** — 8, 12, or 16 rows; low/medium/high risk presets (up to 1000x multipliers); adjustable center bias to simulate a rigged board
- **Batch simulation** — auto-drop 100 balls to see distributions form fast
- **Animated physics** — ball paths are pre-computed from the binomial model, then animated over the pegboard

## Architecture: Animation Without a Physics Engine

The board can animate 100+ balls at 60 FPS because it never simulates physics. When you drop a ball, `simulate_drop()` samples the binomial model and decides the outcome **before anything moves**. The L/R path is compiled into a list of peg waypoints once at spawn, and each frame the ball's position is a closed-form parametric curve — parabolic arcs, gravity easing, squash & stretch — instead of collision detection or rigid-body integration. Cost per ball per frame is O(1), independent of board size.

![Architecture diagram](assets/architecture.png)

*Regenerate the diagram with `python tools/generate_architecture_diagram.py`.*

## The Math

Each ball hits `n` pegs and bounces left or right with probability `(1 - p)` / `p`. The slot it lands in follows a **binomial distribution**:

```
P(slot k) = C(n, k) · p^k · (1 - p)^(n - k)
```

The game computes:

- **Expected Value**: `EV = Σ P(k) · M(k)` — a fair game has EV = 1.0; this one pays back about $0.99 per $1
- **House Edge**: `(1 - EV) × 100%`
- **Actual RTP**: total returned / total wagered across your session, so you can watch it converge to the theoretical EV

Setting the center bias away from 0.5 skews the distribution, demonstrating how a "rigged" board shifts outcomes while the payouts stay symmetric.

## Quickstart

```bash
git clone https://github.com/Shuvashis-dev/educational-plinko.git
cd educational-plinko
pip install -r requirements.txt
python main.py
```

Requires Python 3.10+.

## Controls

| Input | Action |
|---|---|
| `Space` / BET button | Drop ball(s) |
| Auto-drop 100 | Batch-drop 100 balls |
| `R` / Reset | Reset balance and stats |
| `P` / Show Probabilities | Toggle the theoretical distribution overlay |
| `+` / `-` | Adjust animation speed |

Rows, risk level, bet amount, balls per drop, and center bias are adjustable from the control panel.

## Project Structure

```
├── main.py                  # Entry point, game loop, event handling
├── engine/
│   ├── plinko_math.py       # Binomial PMF, EV, house edge, simulation
│   ├── game_state.py        # Balance, betting, session stats, multiplier presets
│   └── ball.py              # Ball state machine and animation
├── ui/
│   ├── game_board.py        # Pegboard rendering and ball animation
│   ├── controls.py          # Sliders, dropdowns, buttons (pygame-gui)
│   ├── distribution_chart.py# Actual vs theoretical distribution
│   ├── stats_panel.py       # Math analysis and session statistics
│   └── history_panel.py     # Recent drops and P/L chart
├── tools/
│   └── generate_architecture_diagram.py  # Rebuilds assets/architecture.png
└── assets/
    ├── theme.json           # pygame-gui theme
    └── architecture.png     # Architecture diagram
```

## Verifying the Install

A headless smoke test boots the app, auto-drops 100 balls, and asserts every payout is processed:

```bash
python smoke_test.py
```

## License

[MIT](LICENSE)
