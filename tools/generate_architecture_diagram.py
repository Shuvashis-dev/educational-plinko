"""Generate the architecture diagram (assets/architecture.png) for the README.

Explains how the game animates hundreds of balls without a physics engine:
binomial pre-computation + waypoint compilation + closed-form parametric curves.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse

# Game palette
GOLD = "#d4af37"
BLUE = "#4a90d9"
PURPLE = "#8e6fc1"
ORANGE = "#e07b39"
GREEN = "#3fae6a"
DARK = "#1a1a2e"
GREY = "#555566"

fig = plt.figure(figsize=(16, 9), dpi=100, facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.axis("off")

ax.text(8, 8.55, "Educational Plinko — Animation Without a Physics Engine",
        ha="center", va="center", fontsize=22, fontweight="bold", color=DARK)
ax.text(8, 8.15, "How 100+ balls animate at 60 FPS: the outcome is computed by math before anything moves",
        ha="center", va="center", fontsize=12.5, color=GREY, style="italic")


def stage_box(x_center, y_center, w, h, color, title, subtitle, lines, tag):
    box = FancyBboxPatch((x_center - w / 2, y_center - h / 2), w, h,
                         boxstyle="round,pad=0.08", linewidth=2.2,
                         edgecolor=color, facecolor=color + "18")
    ax.add_patch(box)
    ax.text(x_center, y_center + h / 2 - 0.32, title, ha="center", va="center",
            fontsize=12, fontweight="bold", color=color)
    ax.text(x_center, y_center + h / 2 - 0.62, subtitle, ha="center", va="center",
            fontsize=8.5, color=GREY, family="monospace")
    ax.text(x_center, y_center - 0.25, lines, ha="center", va="center",
            fontsize=9, color=DARK, linespacing=1.5)
    ax.text(x_center, y_center - h / 2 + 0.28, tag, ha="center", va="center",
            fontsize=8, color=color, style="italic", fontweight="bold")


Y = 6.35
W, H = 2.72, 2.15

stage_box(1.72, Y, W, H, BLUE,
          "1 · INPUT", "main.py",
          "Player presses BET\nor Space\n\nevent loop\nsyncs bet settings",
          "user intent")

stage_box(4.88, Y, W, H, GOLD,
          "2 · MATH ENGINE", "engine/plinko_math.py",
          "simulate_drop()\n\nn Bernoulli trials →\npath [1,0,1,1,…]\nslot k = Σ path",
          "outcome decided in O(n)\nbefore anything moves")

stage_box(8.04, Y, W, H, PURPLE,
          "3 · PATH COMPILE", "engine/ball.py",
          "_build_waypoints()\n\nL/R path + peg geometry\n→ (x, y) waypoint list",
          "compiled once, at spawn")

stage_box(11.20, Y, W, H, ORANGE,
          "4 · ANIMATION", "engine/ball.py",
          "update() each frame:\n\nparabolic arc, gravity\neasing, wobble, squash\n& stretch, peg flash",
          "O(1) per ball per frame\nclosed-form, no decisions")

stage_box(14.36, Y, W, H, GREEN,
          "5 · SETTLEMENT", "engine/game_state.py",
          "place_bet()\n\npayout = bet × mult[k]\n→ stats, distribution\nchart, P/L history",
          "result was known\nsince step 2")

for x0, x1 in [(3.08, 3.50), (6.24, 6.66), (9.40, 9.82), (12.56, 12.98)]:
    ax.add_patch(FancyArrowPatch((x0, Y), (x1, Y), arrowstyle="-|>",
                                 mutation_scale=22, linewidth=2.2, color=GREY))

# --- Inset: one animation segment, drawn with the game's actual math ---
ix0, iy0, iw, ih = 0.55, 2.05, 7.1, 2.75
frame = FancyBboxPatch((ix0, iy0), iw, ih, boxstyle="round,pad=0.08",
                       linewidth=1.4, edgecolor="#cccccc", facecolor="#fafafc")
ax.add_patch(frame)
ax.text(ix0 + iw / 2, iy0 + ih - 0.28,
        "One segment, drawn with the game's own equations",
        ha="center", va="center", fontsize=11, fontweight="bold", color=DARK)

# Reproduce Ball._interpolate_bounce for one segment
# (plotted y-up, so the arc offset is added to make the parabola rise on screen)
prev, nxt = np.array([0.0, 0.0]), np.array([1.0, -1.0])
dx, dy = nxt - prev
arc_h = abs(dx) * 0.45

t_arc = np.linspace(0, 0.82, 120)
a = t_arc / 0.82
h_t = 1 - (1 - a) ** 2                      # horizontal ease-out
v_t = a ** 2                                # vertical gravity feel
arc_off = -4 * arc_h * a * (a - 1)          # parabola, peaks mid-flight
xs_arc = prev[0] + dx * h_t
ys_arc = prev[1] + dy * v_t + arc_off

t_b = np.linspace(0.82, 1.0, 40)
b = (t_b - 0.82) / 0.18
settle = 1 - (1 - b) ** 3                   # ease-out cubic
xs_b = prev[0] + dx * (0.85 + 0.15 * settle)
ys_b = prev[1] + dy * (0.75 + 0.25 * settle)

px, py = ix0 + 0.75, iy0 + 0.45             # plot origin inside frame
sx, sy = 3.4, 1.3                           # plot scale

ax.plot(px + xs_arc * sx, py + (ys_arc + 1) * sy, color=GOLD, lw=2.6, zorder=3)
ax.plot(px + xs_b * sx, py + (ys_b + 1) * sy, color=ORANGE, lw=2.6, zorder=3)

# Pegs at segment start and end
for w in (prev, nxt):
    ax.add_patch(plt.Circle((px + w[0] * sx, py + (w[1] + 1) * sy), 0.075,
                            color=BLUE, zorder=4))
    ax.add_patch(plt.Circle((px + w[0] * sx, py + (w[1] + 1) * sy), 0.13,
                            fill=False, color=BLUE, lw=1.2, zorder=4))

# Squashed ball at contact point
cx, cy = px + xs_b[-1] * sx, py + (ys_b[-1] + 1) * sy
ax.add_patch(Ellipse((cx - 0.16, cy + 0.09), 0.38, 0.22, color=GOLD, zorder=4))

apex_i = int(np.argmax(ys_arc))
apex_x = px + xs_arc[apex_i] * sx
apex_y = py + (ys_arc[apex_i] + 1) * sy
ax.annotate("ARC phase · t < 0.82\n$y = dy·t^2 - 4h·t(t-1)$\n(parabola + gravity easing)",
            xy=(apex_x, apex_y), xytext=(px + 1.12 * sx, py + 0.82 * sy),
            fontsize=8.5, color=DARK, ha="left",
            arrowprops=dict(arrowstyle="->", color=GREY, lw=1.2))
ax.annotate("BOUNCE phase · t > 0.82\nsquash & stretch, sine vibration,\ncubic settle onto the peg",
            xy=(cx - 0.18, cy - 0.10), xytext=(px + 1.18 * sx, py + 0.12 * sy),
            fontsize=8.5, color=DARK, ha="left",
            arrowprops=dict(arrowstyle="->", color=GREY, lw=1.2))

# --- Right panel: what is NOT computed ---
rx0, ry0, rw, rh = 8.15, 2.05, 7.35, 2.75
frame2 = FancyBboxPatch((rx0, ry0), rw, rh, boxstyle="round,pad=0.08",
                        linewidth=1.4, edgecolor="#cccccc", facecolor="#fafafc")
ax.add_patch(frame2)
ax.text(rx0 + rw / 2, ry0 + rh - 0.28, "What a physics engine would do — and this never runs",
        ha="center", va="center", fontsize=11, fontweight="bold", color=DARK)

left_items = ("✗  collision detection (ball vs every peg)\n"
              "✗  rigid-body integration per frame\n"
              "✗  bounce impulses, friction, restitution\n"
              "✗  runtime outcome decisions")
right_items = ("✓  one binomial sample at spawn\n"
               "✓  waypoint lookup per segment\n"
               "✓  closed-form parametric curves\n"
               "✓  peg flashes are pure timers")
ax.text(rx0 + 0.35, ry0 + rh - 0.75, left_items, fontsize=9.5, va="top",
        color="#a03030", linespacing=1.7, family="monospace")
ax.text(rx0 + rw * 0.60, ry0 + rh - 0.75, right_items, fontsize=9.5, va="top",
        color="#2a7a4a", linespacing=1.7, family="monospace")

# --- Bottom banner ---
banner = FancyBboxPatch((0.55, 0.55), 14.95, 1.05, boxstyle="round,pad=0.08",
                        linewidth=0, facecolor=DARK)
ax.add_patch(banner)
ax.text(8, 1.32, "THE RESULT", ha="center", fontsize=10, color=GOLD, fontweight="bold")
ax.text(8, 0.92,
        "Animation cost is independent of board complexity — every ball is a few sine/cubic evaluations per frame.  "
        "Auto-drop 100 spawns a hundred balls and the frame rate doesn't move.",
        ha="center", va="center", fontsize=11, color="white")

fig.savefig("assets/architecture.png", dpi=100, facecolor="white",
            bbox_inches="tight", pad_inches=0.25)
print("saved assets/architecture.png")
