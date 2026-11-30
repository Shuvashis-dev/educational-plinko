"""Ball animation system — pre-calculated path with realistic bounce arcs."""

import pygame
import numpy as np
from enum import Enum
from typing import List, Tuple
import math
import random


class BallState(Enum):
    FALLING = "falling"
    BOUNCING = "bouncing"  # Brief pause at peg
    LANDED = "landed"
    DONE = "done"


class Ball:
    """Animated ball that bounces between pegs along a pre-calculated path.

    Animation phases per segment:
      1. ARC phase (0.0 → 0.85): Ball travels in parabolic arc from peg to peg
      2. BOUNCE phase (0.85 → 1.0): Ball decelerates into peg, brief contact wobble

    This creates the illusion of hitting each peg and deflecting off.
    """

    def __init__(self, path: List[int], peg_positions: List[List[Tuple[float, float]]],
                 slot_positions: List[Tuple[float, float]], start_x: float, start_y: float,
                 ball_id: int = 0, speed_mult: float = 1.0):
        self.ball_id = ball_id
        self.state = BallState.FALLING
        self.path = path
        self.speed_mult = speed_mult

        # Build waypoints from path
        self.waypoints = self._build_waypoints(path, peg_positions, slot_positions, start_x, start_y)
        self.current_segment = 0
        self.segment_progress = 0.0

        # Pre-generate random wobble offsets per segment for natural feel
        self.wobble_offsets = [random.uniform(-3.5, 3.5) for _ in range(len(self.waypoints))]
        self.arc_heights = [random.uniform(0.25, 0.45) for _ in range(len(self.waypoints))]

        # Animation params
        self.base_speed = 2.8  # segments per second at 1x (slightly slower for bounce feel)
        self.x = start_x
        self.y = start_y
        self.radius = 6
        self.color = (255, 200, 50)
        self.trail: List[Tuple[float, float, float]] = []  # (x, y, age)
        self.trail_max = 12
        self.landing_timer = 0.0
        self.landing_duration = 0.5
        self.slot_index = sum(path)

        # Bounce state
        self.bounce_phase = 0.0  # 0-1 within bounce contact
        self.hit_peg = False  # True during peg contact frame (for visual flash)
        self.squash = 1.0  # Vertical squash factor (1.0 = normal, <1 = squashed)

    def _build_waypoints(self, path, peg_positions, slot_positions, start_x, start_y):
        """Convert L/R path to list of (x, y) waypoints."""
        waypoints = [(start_x, start_y)]

        col = 0
        for row_idx, direction in enumerate(path):
            col += direction
            if row_idx < len(peg_positions) and col < len(peg_positions[row_idx]):
                peg_x, peg_y = peg_positions[row_idx][col]
                waypoints.append((peg_x, peg_y))

        # Final waypoint: landing slot
        final_slot = sum(path)
        if final_slot < len(slot_positions):
            slot_x, slot_y = slot_positions[final_slot]
            waypoints.append((slot_x, slot_y))

        return waypoints

    def update(self, dt: float):
        """Advance ball animation by dt seconds."""
        if self.state == BallState.DONE:
            return

        if self.state == BallState.LANDED:
            self.landing_timer += dt
            if self.landing_timer >= self.landing_duration:
                self.state = BallState.DONE
            return

        self.hit_peg = False

        if self.state in (BallState.FALLING, BallState.BOUNCING):
            # Advance progress through current segment
            # Speed increases slightly as ball falls (gravity acceleration feel)
            gravity_factor = 1.0 + (self.current_segment / max(1, len(self.waypoints))) * 0.4
            speed = self.base_speed * self.speed_mult * gravity_factor
            self.segment_progress += speed * dt

            # Check if ball just hit a peg (transition into bounce zone)
            if self.segment_progress >= 0.82 and self.state == BallState.FALLING:
                self.state = BallState.BOUNCING
                self.hit_peg = True

            while self.segment_progress >= 1.0 and self.state != BallState.DONE:
                self.segment_progress -= 1.0
                self.current_segment += 1
                self.state = BallState.FALLING  # Reset to arc phase for next segment

                if self.current_segment >= len(self.waypoints) - 1:
                    self.state = BallState.LANDED
                    self.segment_progress = 0.0
                    final = self.waypoints[-1]
                    self.x, self.y = final
                    self.squash = 1.0
                    return

            # Interpolate position with bounce arc
            if self.current_segment < len(self.waypoints) - 1:
                self._interpolate_bounce()

                # Update trail
                self.trail.append((self.x, self.y, 0.0))
                if len(self.trail) > self.trail_max:
                    self.trail.pop(0)

        # Age trail entries
        self.trail = [(x, y, age + dt) for x, y, age in self.trail]

    def _interpolate_bounce(self):
        """Calculate ball position with parabolic arc + peg bounce effect."""
        t = self.segment_progress
        prev = self.waypoints[self.current_segment]
        next_wp = self.waypoints[self.current_segment + 1]
        seg_idx = min(self.current_segment, len(self.wobble_offsets) - 1)

        dx = next_wp[0] - prev[0]
        dy = next_wp[1] - prev[1]

        if t < 0.82:
            # ARC PHASE: Parabolic trajectory between pegs
            # Remap t from [0, 0.82] to [0, 1] for the arc
            arc_t = t / 0.82

            # Horizontal: ease-out (fast departure from peg, slows approaching next)
            h_t = 1.0 - (1.0 - arc_t) ** 2
            self.x = prev[0] + dx * h_t

            # Vertical: parabolic arc (ball arcs UP slightly then falls DOWN)
            # The arc height is proportional to horizontal distance
            arc_height = abs(dx) * self.arc_heights[seg_idx]
            # Parabola: -4h*t*(t-1) gives arc peaking at t=0.5
            arc_offset = -4.0 * arc_height * arc_t * (arc_t - 1.0)
            # Vertical progress with gravity acceleration
            v_t = arc_t * arc_t  # quadratic = gravity feel
            self.y = prev[1] + dy * v_t - arc_offset

            # Add subtle horizontal wobble for natural randomness
            wobble = self.wobble_offsets[seg_idx] * math.sin(arc_t * math.pi)
            self.x += wobble

            self.squash = 1.0

        else:
            # BOUNCE PHASE: Ball decelerates into peg, brief squash + deflect
            # Remap t from [0.82, 1.0] to [0, 1] for bounce
            bounce_t = (t - 0.82) / 0.18

            # Position converges on the peg with damped oscillation
            # Ball "settles" onto the peg briefly
            settle = 1.0 - (1.0 - bounce_t) ** 3  # ease-out cubic

            self.x = prev[0] + dx * (0.85 + 0.15 * settle)
            self.y = prev[1] + dy * (0.75 + 0.25 * settle)

            # Squash effect at contact (ball compresses slightly)
            if bounce_t < 0.4:
                # Squashing in
                self.squash = 1.0 - 0.3 * math.sin(bounce_t / 0.4 * math.pi)
            else:
                # Recovering
                recover_t = (bounce_t - 0.4) / 0.6
                self.squash = 0.7 + 0.3 * (1.0 - (1.0 - recover_t) ** 2)

            # Small rebound vibration at contact point
            if bounce_t < 0.5:
                vibration = math.sin(bounce_t * 25) * 2.0 * (1.0 - bounce_t * 2)
                self.x += vibration

    def draw(self, surface: pygame.Surface):
        """Render the ball with trail and bounce effects."""
        if self.state == BallState.DONE:
            return

        # Draw trail (fading, thinning)
        for i, (tx, ty, age) in enumerate(self.trail):
            progress = (i + 1) / len(self.trail)
            fade = progress * max(0, 1.0 - age * 3)
            if fade <= 0:
                continue
            trail_radius = max(1, int(self.radius * 0.5 * fade))
            trail_color = (
                int(self.color[0] * fade * 0.6),
                int(self.color[1] * fade * 0.6),
                int(self.color[2] * fade * 0.3),
            )
            pygame.draw.circle(surface, trail_color, (int(tx), int(ty)), trail_radius)

        # Draw main ball
        if self.state == BallState.LANDED:
            # Landing bounce animation
            bounce_decay = math.exp(-self.landing_timer * 8)
            bounce_y = -abs(math.sin(self.landing_timer * 18)) * 8 * bounce_decay
            draw_x = int(self.x)
            draw_y = int(self.y + bounce_y)
            # Glow
            pygame.draw.circle(surface, (255, 255, 200), (draw_x, draw_y), self.radius + 3)
            pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        else:
            draw_x = int(self.x)
            draw_y = int(self.y)

            # Apply squash/stretch (vertical compression = horizontal expansion)
            r_x = int(self.radius * (2.0 - self.squash))  # wider when squashed
            r_y = int(self.radius * self.squash)           # shorter when squashed

            # Glow layer (slightly larger, dimmer)
            glow_color = (180, 160, 80) if not self.hit_peg else (255, 255, 200)
            pygame.draw.ellipse(surface, glow_color,
                                (draw_x - r_x - 2, draw_y - r_y - 2,
                                 (r_x + 2) * 2, (r_y + 2) * 2))

            # Main ball (ellipse for squash effect)
            ball_color = self.color if not self.hit_peg else (255, 255, 150)
            pygame.draw.ellipse(surface, ball_color,
                                (draw_x - r_x, draw_y - r_y, r_x * 2, r_y * 2))

            # Highlight (small bright spot for 3D feel)
            highlight_r = max(2, r_x // 3)
            pygame.draw.circle(surface, (255, 255, 230),
                               (draw_x - r_x // 3, draw_y - r_y // 3), highlight_r)

    @property
    def is_active(self) -> bool:
        return self.state != BallState.DONE
