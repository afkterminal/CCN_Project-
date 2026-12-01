"""Display-independent rules for Soccer Catch. Coordinates are in pixels."""
from dataclasses import dataclass
import random

WIDTH, HEIGHT = 960, 680
BASKET_WIDTH, BASKET_HEIGHT = 140, 68
BALL_RADIUS = 18


@dataclass
class Ball:
    x: float
    y: float = -BALL_RADIUS
    rotation: float = 0


class Game:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.reset()

    def reset(self):
        self.x = (WIDTH - BASKET_WIDTH) / 2
        self.y = HEIGHT - BASKET_HEIGHT - 34
        self.score = 0
        self.elapsed = 0.0
        self.spawn_in = 0.6
        self.balls = []
        self.over = False

    @property
    def level(self):
        return 1 + int(self.elapsed // 12)

    @property
    def ball_speed(self):
        return 155 + (self.level - 1) * 24

    @property
    def basket_speed(self):
        return 390 + (self.level - 1) * 25

    def update(self, dt, keys):
        if self.over:
            return
        # Small simulation steps avoid tunneling through the basket after a slow frame.
        remaining = min(max(dt, 0), 0.25)
        while remaining > 0 and not self.over:
            step = min(remaining, 1 / 120)
            self._step(step, keys)
            remaining -= step

    def _step(self, dt, keys):
        self.elapsed += dt
        dx = int('right' in keys) - int('left' in keys)
        dy = int('down' in keys) - int('up' in keys)
        scale = 0.70710678 if dx and dy else 1
        self.x = max(12, min(WIDTH - BASKET_WIDTH - 12,
                            self.x + dx * self.basket_speed * dt * scale))
        self.y = max(110, min(HEIGHT - BASKET_HEIGHT - 12,
                             self.y + dy * self.basket_speed * dt * scale))
        self.spawn_in -= dt
        if self.spawn_in <= 0:
            self.balls.append(Ball(self.rng.uniform(BALL_RADIUS + 14,
                                                    WIDTH - BALL_RADIUS - 14)))
            self.spawn_in += max(0.75, 1.8 - (self.level - 1) * 0.09)
        for ball in self.balls[:]:
            previous_bottom = ball.y + BALL_RADIUS
            ball.y += self.ball_speed * dt
            ball.rotation += 90 * dt
            # Catch at the open rim; entering the side of the net is not a catch.
            if (previous_bottom <= self.y + 8 and ball.y + BALL_RADIUS >= self.y
                    and self.x <= ball.x <= self.x + BASKET_WIDTH):
                self.balls.remove(ball)
                self.score += 1
            elif ball.y + BALL_RADIUS >= HEIGHT:
                self.over = True
                break
