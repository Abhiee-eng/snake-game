"""Core game entities: Snake, Food, Particle effects, and FloatingText."""

from collections import deque
import math
import random
from typing import Iterable

import pygame

import settings as cfg


GridPos = tuple[int, int]


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    return (
        int(lerp(c1[0], c2[0], t)),
        int(lerp(c1[1], c2[1], t)),
        int(lerp(c1[2], c2[2], t)),
    )


def grid_to_pixel_center(pos: GridPos) -> tuple[float, float]:
    """Convert a grid coordinate to the pixel center of that cell."""
    return (
        cfg.BOARD_X + pos[0] * cfg.GRID_CELL_SIZE + cfg.GRID_CELL_SIZE / 2,
        cfg.BOARD_Y + pos[1] * cfg.GRID_CELL_SIZE + cfg.GRID_CELL_SIZE / 2,
    )


class Snake:
    """Grid-based snake with buffered input and smooth interpolated rendering."""

    def __init__(self) -> None:
        self.body: deque[GridPos] = deque()
        self.prev_body: list[GridPos] = []
        self.direction: GridPos = cfg.RIGHT
        self.pending_directions: deque[GridPos] = deque(maxlen=2)
        self.grow_pending: int = 0
        self.reset()

    def reset(self) -> None:
        """Reset snake to the center of the playfield moving right."""
        start_x = cfg.GRID_COLS // 2
        start_y = cfg.GRID_ROWS // 2
        self.direction = cfg.RIGHT
        self.pending_directions.clear()
        self.grow_pending = 0
        self.body = deque(
            (start_x - i, start_y) for i in range(cfg.INITIAL_SNAKE_LENGTH)
        )
        self.prev_body = list(self.body)

    @property
    def head(self) -> GridPos:
        return self.body[0]

    def queue_direction(self, new_dir: GridPos) -> None:
        """Queue a turn while strictly preventing direct 180-degree reversals."""
        reference = self.pending_directions[-1] if self.pending_directions else self.direction
        if new_dir == reference:
            return
        if new_dir == cfg.OPPOSITE_DIRECTIONS.get(reference):
            return
        self.pending_directions.append(new_dir)

    def advance(self) -> GridPos:
        """Move the snake forward one grid cell and return the new head position."""
        self.prev_body = list(self.body)
        if self.pending_directions:
            self.direction = self.pending_directions.popleft()

        hx, hy = self.body[0]
        dx, dy = self.direction
        new_head = (hx + dx, hy + dy)
        self.body.appendleft(new_head)

        if self.grow_pending > 0:
            self.grow_pending -= 1
            # Keep previous tail duplicated so the tail stays smooth while growing
            self.prev_body.append(self.prev_body[-1])
        else:
            self.body.pop()

        return new_head

    def grow(self, segments: int = 1) -> None:
        self.grow_pending += segments

    def hits_wall(self) -> bool:
        hx, hy = self.head
        return hx < 0 or hx >= cfg.GRID_COLS or hy < 0 or hy >= cfg.GRID_ROWS

    def hits_self(self) -> bool:
        head = self.head
        return any(segment == head for i, segment in enumerate(self.body) if i > 0)

    def _interpolated_points(self, alpha: float) -> list[tuple[float, float]]:
        """Return smoothly interpolated pixel centers for each segment."""
        alpha = max(0.0, min(1.0, alpha))
        points: list[tuple[float, float]] = []
        body_list = list(self.body)
        prev_count = len(self.prev_body)
        for idx, curr in enumerate(body_list):
            prev = self.prev_body[idx] if idx < prev_count else curr
            gx = lerp(prev[0], curr[0], alpha)
            gy = lerp(prev[1], curr[1], alpha)
            px = cfg.BOARD_X + gx * cfg.GRID_CELL_SIZE + cfg.GRID_CELL_SIZE / 2
            py = cfg.BOARD_Y + gy * cfg.GRID_CELL_SIZE + cfg.GRID_CELL_SIZE / 2
            points.append((px, py))
        return points

    def draw(
        self,
        surface: pygame.Surface,
        glow_surface: pygame.Surface,
        alpha: float,
        food_center: tuple[float, float],
        elapsed_time: float,
        flash_red: bool = False,
    ) -> None:
        """Draw the neon snake with soft glow, tapered tail, and expressive eyes."""
        points = self._interpolated_points(alpha)
        if not points:
            return

        total = len(points)
        base_radius = cfg.GRID_CELL_SIZE * 0.44

        # Soft neon outer halo painted on glow_surface (rendered UNDER the snake)
        glow_color = cfg.ACCENT_DANGER if flash_red else cfg.SNAKE_GLOW
        for idx in range(total - 1, -1, -1):
            t = idx / max(1, total - 1)
            r = int(base_radius * lerp(1.55, 1.15, t))
            alpha_val = int(lerp(32, 14, t))
            pygame.draw.circle(glow_surface, (*glow_color, alpha_val), points[idx], r)

        # Draw connected rounded body segments from tail to head so turns stay seamless
        for idx in range(total - 1, 0, -1):
            t = idx / max(1, total - 1)
            if flash_red:
                color = lerp_color((255, 108, 128), (155, 32, 56), t)
            else:
                color = lerp_color(cfg.SNAKE_BODY_START, cfg.SNAKE_BODY_END, t)
            radius = max(5.0, base_radius * lerp(0.96, 0.66, t))
            p1 = points[idx]
            p2 = points[idx - 1]
            # Fill bridge between consecutive points with smooth intermediate circles
            pygame.draw.line(surface, color, p1, p2, int(radius * 2))
            pygame.draw.circle(surface, color, p1, radius)

            # Subtle dorsal sheen along body
            if idx % 2 == 0 and idx < total - 1:
                hi_color = lerp_color((140, 255, 196), color, 0.62)
                if flash_red:
                    hi_color = lerp_color((255, 190, 200), color, 0.62)
                pygame.draw.circle(surface, hi_color, p1, max(1.8, radius * 0.28))

        # Head segment with crisp bright crown
        hx, hy = points[0]
        head_color = (255, 122, 142) if flash_red else cfg.SNAKE_HEAD
        head_radius = base_radius * 1.08
        pygame.draw.circle(surface, head_color, (hx, hy), head_radius)
        pygame.draw.circle(
            surface,
            (205, 255, 224) if not flash_red else (255, 210, 218),
            (hx - self.direction[0] * 1.8, hy - self.direction[1] * 1.8),
            head_radius * 0.50,
        )

        # Tiny animated tongue flick when close to food
        dx, dy = self.direction
        dist_to_food = math.hypot(food_center[0] - hx, food_center[1] - hy)
        if not flash_red and dist_to_food < cfg.GRID_CELL_SIZE * 3.5:
            flick = (math.sin(elapsed_time * 18.0) + 1.0) * 0.5
            tongue_len = 5.0 + flick * 6.0
            tx = hx + dx * (head_radius + tongue_len)
            ty = hy + dy * (head_radius + tongue_len)
            base_x = hx + dx * (head_radius - 1.0)
            base_y = hy + dy * (head_radius - 1.0)
            pygame.draw.line(surface, cfg.FOOD_PRIMARY, (base_x, base_y), (tx, ty), 2)
            # Forked tip
            px, py = -dy, dx
            pygame.draw.line(surface, cfg.FOOD_PRIMARY, (tx, ty), (tx + dx * 2 + px * 2.5, ty + dy * 2 + py * 2.5), 1)
            pygame.draw.line(surface, cfg.FOOD_PRIMARY, (tx, ty), (tx + dx * 2 - px * 2.5, ty + dy * 2 - py * 2.5), 1)

        # Expressive eyes facing movement direction
        perp_x, perp_y = -dy, dx
        eye_offset_fwd = 3.2
        eye_offset_side = 4.2
        for side in (-1, 1):
            ex = hx + dx * eye_offset_fwd + perp_x * eye_offset_side * side
            ey = hy + dy * eye_offset_fwd + perp_y * eye_offset_side * side
            pygame.draw.circle(surface, cfg.SNAKE_EYE, (ex, ey), 2.7)
            pygame.draw.circle(surface, (240, 255, 250), (ex + dx * 0.8 - 0.5, ey + dy * 0.8 - 0.5), 1.0)


class Food:
    """Glowing pulsing food orb spawned on an unoccupied grid cell."""

    def __init__(self) -> None:
        self.position: GridPos = (0, 0)
        self.spawn_time: float = 0.0

    def spawn(self, occupied: Iterable[GridPos], current_time: float = 0.0) -> None:
        """Pick a random free cell anywhere on the board."""
        occupied_set = set(occupied)
        empty_cells = [
            (x, y)
            for x in range(cfg.GRID_COLS)
            for y in range(cfg.GRID_ROWS)
            if (x, y) not in occupied_set
        ]
        if not empty_cells:
            return
        self.position = random.choice(empty_cells)
        self.spawn_time = current_time

    @property
    def center(self) -> tuple[float, float]:
        return grid_to_pixel_center(self.position)

    def draw(
        self,
        surface: pygame.Surface,
        glow_surface: pygame.Surface,
        elapsed_time: float,
    ) -> None:
        """Render the pulsing neon orb with bloom halo and expanding ripple."""
        cx, cy = self.center
        age = max(0.0, elapsed_time - self.spawn_time)
        pop_scale = min(1.0, age / 0.16)
        pulse = 1.0 + 0.13 * math.sin(elapsed_time * 6.0)
        radius = cfg.GRID_CELL_SIZE * 0.36 * pop_scale * pulse

        # Outer expanding ripple ring
        ring_phase = (elapsed_time * 1.15) % 1.0
        ring_radius = cfg.GRID_CELL_SIZE * (0.45 + ring_phase * 0.68)
        ring_alpha = int((1.0 - ring_phase) * 90)
        pygame.draw.circle(glow_surface, (*cfg.FOOD_GLOW, ring_alpha), (cx, cy), ring_radius, width=2)

        # Soft radiant bloom
        pygame.draw.circle(glow_surface, (*cfg.FOOD_GLOW, 68), (cx, cy), radius * 2.15)
        pygame.draw.circle(glow_surface, (*cfg.FOOD_GLOW, 95), (cx, cy), radius * 1.45)

        # Main glowing orb + specular highlight
        pygame.draw.circle(surface, cfg.FOOD_PRIMARY, (cx, cy), max(2.0, radius))
        pygame.draw.circle(surface, cfg.FOOD_CORE, (cx - radius * 0.28, cy - radius * 0.28), max(1.0, radius * 0.38))


class Particle:
    """Short-lived neon spark emitted on food collection or collision."""

    def __init__(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        speed_range: tuple[float, float] = (50.0, 190.0),
    ) -> None:
        angle = random.uniform(0.0, math.tau)
        speed = random.uniform(*speed_range)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.life = random.uniform(0.32, 0.62)
        self.max_life = self.life
        self.size = random.uniform(2.2, 5.0)

    def update(self, dt: float) -> bool:
        """Advance particle motion. Returns False when expired."""
        self.life -= dt
        if self.life <= 0:
            return False
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.94
        self.vy *= 0.94
        return True

    def draw(self, surface: pygame.Surface) -> None:
        ratio = max(0.0, self.life / self.max_life)
        radius = max(1.0, self.size * ratio)
        alpha = int(255 * ratio)
        pygame.draw.circle(surface, (*self.color, alpha), (self.x, self.y), radius)


class FloatingText:
    """Rising fading score popup (e.g. +10 or SPEED UP!)."""

    def __init__(
        self,
        text: str,
        x: float,
        y: float,
        color: tuple[int, int, int] = cfg.SNAKE_BODY_START,
        duration: float = 0.85,
    ) -> None:
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.life = duration
        self.max_life = duration

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0:
            return False
        self.y -= 36.0 * dt
        return True

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        alpha = int(255 * max(0.0, self.life / self.max_life))
        rendered = font.render(self.text, True, self.color)
        rendered.set_alpha(alpha)
        rect = rendered.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rendered, rect)
