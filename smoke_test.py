"""Headless smoke test: boots the app with a dummy video driver, drops balls,
runs frames until payouts settle, and saves a screenshot to assets/."""

import os
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
from main import PlinkoApp

app = PlinkoApp()

# Drop a batch so stats, chart and history have data
app._handle_auto_drop()

frames = 0
max_frames = 3000
while frames < max_frames:
    dt = app.clock.tick(60) / 1000.0
    app._update(dt)
    app._draw()
    frames += 1
    # Stop shortly after all payouts are processed and balls are gone
    if not app.pending_balls and not app.board.balls and frames > 120:
        break

os.makedirs("assets", exist_ok=True)
pygame.image.save(app.screen, os.path.join("assets", "screenshot.png"))

print(f"OK: ran {frames} frames")
print(f"Balls simulated: {app.game.stats.total_drops}")
print(f"Balance after run: {app.game.balance:.2f}")
assert app.game.stats.total_drops == 100, "Expected 100 processed drops"
pygame.quit()
