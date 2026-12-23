"""Main SnakeGame controller managing states, loop, physics, and rendering."""

import math
import random

import pygame

import settings as cfg
from entities import FloatingText, Food, Particle, Snake
from score_manager import ScoreManager
from sound import SoundManager
from ui import Button, draw_key_chip, draw_speaker_icon, load_font


class SnakeGame:
    """Coordinates gameplay logic, audio, input, UI overlays, and rendering."""

    STATE_START = "START"
    STATE_PLAYING = "PLAYING"
    STATE_PAUSED = "PAUSED"
    STATE_GAME_OVER = "GAME_OVER"

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT))
        pygame.display.set_caption(cfg.WINDOW_TITLE)
        self.clock = pygame.time.Clock()

        # Typography
        self.font_title = load_font(58, bold=True)
        self.font_heading = load_font(36, bold=True)
        self.font_button = load_font(20, bold=True)
        self.font_hud_label = load_font(12, bold=True)
        self.font_hud_value = load_font(22, bold=True)
        self.font_body = load_font(16, bold=False)
        self.font_small = load_font(13, bold=True)
        self.font_popup = load_font(16, bold=True)

        # Systems
        self.score_manager = ScoreManager(cfg.HIGH_SCORE_FILE)
        self.sound = SoundManager()

        # Pre-rendered background grid surface for smooth 60 FPS performance
        self.board_surface = self._build_board_surface()
        self.glow_surface = pygame.Surface((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.entity_surface = pygame.Surface((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.fx_surface = pygame.Surface((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), pygame.SRCALPHA)

        # Game objects
        self.snake = Snake()
        self.food = Food()
        self.particles: list[Particle] = []
        self.popups: list[FloatingText] = []

        # Game state variables
        self.state = self.STATE_START
        self.score = 0
        self.level = 1
        self.new_record = False
        self.elapsed_time = 0.0
        self.move_timer = 0.0
        self.shake_timer = 0.0
        self.running = True
        self.food.spawn(self.snake.body, self.elapsed_time)

        # UI controls
        self.start_button = Button(
            pygame.Rect(cfg.WINDOW_WIDTH // 2 - 110, 392, 220, 52),
            "START GAME",
            self.font_button,
        )
        self.resume_button = Button(
            pygame.Rect(cfg.WINDOW_WIDTH // 2 - 110, 304, 220, 48),
            "RESUME",
            self.font_button,
        )
        self.pause_restart_button = Button(
            pygame.Rect(cfg.WINDOW_WIDTH // 2 - 110, 366, 220, 44),
            "RESTART",
            self.font_button,
            bg_color=cfg.SECONDARY_BTN_BG,
            hover_color=cfg.SECONDARY_BTN_HOVER,
            text_color=cfg.TEXT_PRIMARY,
            border_color=cfg.HUD_BORDER,
        )
        self.restart_button = Button(
            pygame.Rect(cfg.WINDOW_WIDTH // 2 - 110, 396, 220, 52),
            "RESTART GAME",
            self.font_button,
        )
        self.mute_rect = pygame.Rect(cfg.WINDOW_WIDTH - 78, 22, 46, 36)

        # Start ambient music gently
        self.sound.start_music()

    @property
    def current_speed(self) -> float:
        """Return current snake speed in grid cells per second."""
        speed = cfg.BASE_SPEED + (self.level - 1) * cfg.SPEED_INCREMENT
        return min(cfg.MAX_SPEED, speed)

    def _build_board_surface(self) -> pygame.Surface:
        """Pre-render the dark checkered grid so each frame blits in one call."""
        surf = pygame.Surface((cfg.BOARD_WIDTH, cfg.BOARD_HEIGHT))
        surf.fill(cfg.BG_BOARD)

        for row in range(cfg.GRID_ROWS):
            for col in range(cfg.GRID_COLS):
                rect = (
                    col * cfg.GRID_CELL_SIZE,
                    row * cfg.GRID_CELL_SIZE,
                    cfg.GRID_CELL_SIZE,
                    cfg.GRID_CELL_SIZE,
                )
                if (row + col) % 2 == 1:
                    pygame.draw.rect(surf, cfg.BG_BOARD_ALT, rect)

        # Subtle grid lines
        for col in range(1, cfg.GRID_COLS):
            x = col * cfg.GRID_CELL_SIZE
            pygame.draw.line(surf, cfg.GRID_LINE, (x, 0), (x, cfg.BOARD_HEIGHT), 1)
        for row in range(1, cfg.GRID_ROWS):
            y = row * cfg.GRID_CELL_SIZE
            pygame.draw.line(surf, cfg.GRID_LINE, (0, y), (cfg.BOARD_WIDTH, y), 1)

        # Crisp micro-dots at grid intersections for modern depth
        for row in range(1, cfg.GRID_ROWS):
            for col in range(1, cfg.GRID_COLS):
                surf.set_at((col * cfg.GRID_CELL_SIZE, row * cfg.GRID_CELL_SIZE), cfg.GRID_DOT)

        return surf

    def reset_game(self) -> None:
        """Reset game state and immediately begin a fresh round."""
        self.snake.reset()
        self.score = 0
        self.level = 1
        self.new_record = False
        self.move_timer = 0.0
        self.shake_timer = 0.0
        self.particles.clear()
        self.popups.clear()
        self.food.spawn(self.snake.body, self.elapsed_time)
        self.state = self.STATE_PLAYING
        self.sound.resume_music()

    def _spawn_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        count: int = 16,
        speed_range: tuple[float, float] = (60.0, 210.0),
    ) -> None:
        for _ in range(count):
            self.particles.append(Particle(x, y, color, speed_range=speed_range))

    def _handle_events(self) -> None:
        key_to_dir = {
            pygame.K_UP: cfg.UP,
            pygame.K_w: cfg.UP,
            pygame.K_DOWN: cfg.DOWN,
            pygame.K_s: cfg.DOWN,
            pygame.K_LEFT: cfg.LEFT,
            pygame.K_a: cfg.LEFT,
            pygame.K_RIGHT: cfg.RIGHT,
            pygame.K_d: cfg.RIGHT,
        }

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                    return
                if event.key == pygame.K_m:
                    self.sound.toggle_mute()
                    self.sound.play_click()
                    continue

                if self.state == self.STATE_START:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.sound.play_click()
                        self.reset_game()
                    continue

                if self.state == self.STATE_PLAYING:
                    if event.key == pygame.K_SPACE:
                        self.state = self.STATE_PAUSED
                        self.sound.pause_music()
                        self.sound.play_click()
                    elif event.key in key_to_dir:
                        self.snake.queue_direction(key_to_dir[event.key])
                    continue

                if self.state == self.STATE_PAUSED:
                    if event.key == pygame.K_SPACE:
                        self.state = self.STATE_PLAYING
                        self.sound.resume_music()
                        self.sound.play_click()
                    elif event.key == pygame.K_r:
                        self.sound.play_click()
                        self.reset_game()
                    continue

                if self.state == self.STATE_GAME_OVER:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                        self.sound.play_click()
                        self.reset_game()
                    continue

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if self.mute_rect.collidepoint(pos):
                    self.sound.toggle_mute()
                    self.sound.play_click()
                    continue

                if self.state == self.STATE_START and self.start_button.handle_click(pos):
                    self.sound.play_click()
                    self.reset_game()
                elif self.state == self.STATE_PAUSED:
                    if self.resume_button.handle_click(pos):
                        self.state = self.STATE_PLAYING
                        self.sound.resume_music()
                        self.sound.play_click()
                    elif self.pause_restart_button.handle_click(pos):
                        self.sound.play_click()
                        self.reset_game()
                elif self.state == self.STATE_GAME_OVER and self.restart_button.handle_click(pos):
                    self.sound.play_click()
                    self.reset_game()

    def _trigger_game_over(self) -> None:
        self.state = self.STATE_GAME_OVER
        self.shake_timer = 0.35
        if self.score_manager.update(self.score):
            self.new_record = True
        self.sound.pause_music()
        self.sound.play_game_over()

        # Emit neon burst along the snake head for tactile feedback
        hx, hy = self.food.center  # fallback
        if self.snake.body:
            head_x, head_y = self.snake.body[0]
            hx = cfg.BOARD_X + max(0, min(cfg.GRID_COLS - 1, head_x)) * cfg.GRID_CELL_SIZE + 10
            hy = cfg.BOARD_Y + max(0, min(cfg.GRID_ROWS - 1, head_y)) * cfg.GRID_CELL_SIZE + 10
        self._spawn_burst(hx, hy, cfg.ACCENT_DANGER, count=28, speed_range=(70.0, 260.0))

    def _step_snake(self) -> None:
        """Advance the snake one logical grid step and resolve collisions/food."""
        new_head = self.snake.advance()

        if self.snake.hits_wall() or self.snake.hits_self():
            self._trigger_game_over()
            return

        if new_head == self.food.position:
            fx, fy = self.food.center
            self.snake.grow(1)
            self.score += cfg.POINTS_PER_FOOD
            if self.score_manager.update(self.score):
                self.new_record = True
            self.sound.play_eat()
            self._spawn_burst(fx, fy, cfg.FOOD_PRIMARY, count=14)
            self._spawn_burst(fx, fy, cfg.SNAKE_BODY_START, count=8)
            self.popups.append(FloatingText(f"+{cfg.POINTS_PER_FOOD}", fx, fy - 10, cfg.SNAKE_HEAD))

            new_level = 1 + (self.score // cfg.POINTS_PER_LEVEL)
            if new_level > self.level:
                self.level = new_level
                self.sound.play_level_up()
                self.popups.append(
                    FloatingText(f"SPEED LV.{self.level}!", fx, fy - 32, cfg.ACCENT_CYAN, duration=1.15)
                )

            self.food.spawn(self.snake.body, self.elapsed_time)

    def _update(self, dt: float) -> None:
        self.elapsed_time += dt
        mouse_pos = pygame.mouse.get_pos()

        # Keep button hover visuals responsive
        self.start_button.update(mouse_pos)
        self.resume_button.update(mouse_pos)
        self.pause_restart_button.update(mouse_pos)
        self.restart_button.update(mouse_pos)

        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

        # Update active visual effects even on Game Over screen
        self.particles = [p for p in self.particles if p.update(dt)]
        self.popups = [f for f in self.popups if f.update(dt)]

        if self.state != self.STATE_PLAYING:
            return

        step_interval = 1.0 / self.current_speed
        self.move_timer += dt
        while self.move_timer >= step_interval:
            self.move_timer -= step_interval
            self._step_snake()
            if self.state != self.STATE_PLAYING:
                break

    def _draw_hud(self) -> None:
        hud_rect = pygame.Rect(*cfg.HUD_RECT)
        pygame.draw.rect(self.screen, cfg.HUD_BG, hud_rect, border_radius=12)
        pygame.draw.rect(self.screen, cfg.HUD_BORDER, hud_rect, width=1, border_radius=12)

        # Score block
        score_lbl = self.font_hud_label.render("SCORE", True, cfg.TEXT_MUTED)
        score_val = self.font_hud_value.render(f"{self.score:04d}", True, cfg.SNAKE_BODY_START)
        self.screen.blit(score_lbl, (hud_rect.x + 22, hud_rect.y + 8))
        self.screen.blit(score_val, (hud_rect.x + 22, hud_rect.y + 23))

        # High Score block
        best_lbl = self.font_hud_label.render("HIGH SCORE", True, cfg.TEXT_MUTED)
        best_val = self.font_hud_value.render(f"{self.score_manager.high_score:04d}", True, cfg.ACCENT_AMBER)
        self.screen.blit(best_lbl, (hud_rect.x + 148, hud_rect.y + 8))
        self.screen.blit(best_val, (hud_rect.x + 148, hud_rect.y + 23))

        # Speed Level block
        spd_lbl = self.font_hud_label.render("SPEED", True, cfg.TEXT_MUTED)
        spd_val = self.font_hud_value.render(f"LV.{self.level}", True, cfg.ACCENT_CYAN)
        self.screen.blit(spd_lbl, (hud_rect.x + 290, hud_rect.y + 8))
        self.screen.blit(spd_val, (hud_rect.x + 290, hud_rect.y + 23))

        # Subtle brand mark / status badge in center-right
        status_text = "PAUSE: SPACE"
        status_color = cfg.TEXT_MUTED
        if self.state == self.STATE_PAUSED:
            status_text = "PAUSED"
            status_color = cfg.ACCENT_AMBER
        elif self.state == self.STATE_GAME_OVER:
            status_text = "GAME OVER"
            status_color = cfg.ACCENT_DANGER
        elif self.state == self.STATE_START:
            status_text = "READY"
            status_color = cfg.SNAKE_HEAD

        status_surf = self.font_small.render(status_text, True, status_color)
        status_rect = status_surf.get_rect(center=(hud_rect.right - 145, hud_rect.centery))
        self.screen.blit(status_surf, status_rect)

        # Mute button
        hovered = self.mute_rect.collidepoint(pygame.mouse.get_pos())
        btn_bg = (30, 46, 72) if hovered else (20, 31, 50)
        pygame.draw.rect(self.screen, btn_bg, self.mute_rect, border_radius=9)
        pygame.draw.rect(self.screen, cfg.HUD_BORDER, self.mute_rect, width=1, border_radius=9)
        icon_color = cfg.TEXT_MUTED if self.sound.muted else cfg.TEXT_PRIMARY
        draw_speaker_icon(self.screen, self.mute_rect.center, icon_color, self.sound.muted)

    def _draw_board(self) -> None:
        self.screen.blit(self.board_surface, (cfg.BOARD_X, cfg.BOARD_Y))
        border_rect = pygame.Rect(cfg.BOARD_X - 2, cfg.BOARD_Y - 2, cfg.BOARD_WIDTH + 4, cfg.BOARD_HEIGHT + 4)
        border_color = cfg.ACCENT_DANGER if self.state == self.STATE_GAME_OVER else cfg.BOARD_BORDER_DIM
        pygame.draw.rect(self.screen, border_color, border_rect, width=2, border_radius=6)

        if self.state == self.STATE_PLAYING:
            pulse = 0.5 + 0.5 * math.sin(self.elapsed_time * 3.0)
            glow_border = (
                int(16 + 10 * pulse),
                int(110 + 75 * pulse),
                int(82 + 45 * pulse),
            )
            pygame.draw.rect(self.screen, glow_border, border_rect, width=2, border_radius=6)

    def _draw_overlay_backdrop(self, alpha: int = 190) -> None:
        backdrop = pygame.Surface((cfg.WINDOW_WIDTH, cfg.WINDOW_HEIGHT), pygame.SRCALPHA)
        backdrop.fill((6, 10, 18, alpha))
        self.screen.blit(backdrop, (0, 0))

    def _draw_start_overlay(self) -> None:
        self._draw_overlay_backdrop(180)
        card = pygame.Rect(cfg.WINDOW_WIDTH // 2 - 240, 148, 480, 356)
        pygame.draw.rect(self.screen, (11, 18, 32), card, border_radius=18)
        pygame.draw.rect(self.screen, (0, 210, 120), card, width=2, border_radius=18)

        # Glowing title
        title_shadow = self.font_title.render("NEON SNAKE", True, (0, 95, 55))
        title_text = self.font_title.render("NEON SNAKE", True, cfg.SNAKE_BODY_START)
        center_x = cfg.WINDOW_WIDTH // 2
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(center_x, 215 + 3)))
        self.screen.blit(title_text, title_text.get_rect(center=(center_x, 215)))

        subtitle = self.font_body.render(
            "Eat glowing orbs, grow longer, beat your best score.",
            True,
            cfg.TEXT_MUTED,
        )
        self.screen.blit(subtitle, subtitle.get_rect(center=(center_x, 260)))

        # Controls hint row
        controls_y = 312
        draw_key_chip(self.screen, "ARROWS / WASD", (center_x - 102, controls_y), self.font_small)
        move_lbl = self.font_small.render("MOVE", True, cfg.TEXT_MUTED)
        self.screen.blit(move_lbl, move_lbl.get_rect(center=(center_x - 102, controls_y + 26)))

        draw_key_chip(self.screen, "SPACE", (center_x + 36, controls_y), self.font_small)
        pause_lbl = self.font_small.render("PAUSE", True, cfg.TEXT_MUTED)
        self.screen.blit(pause_lbl, pause_lbl.get_rect(center=(center_x + 36, controls_y + 26)))

        draw_key_chip(self.screen, "M", (center_x + 124, controls_y), self.font_small)
        mute_lbl = self.font_small.render("MUTE", True, cfg.TEXT_MUTED)
        self.screen.blit(mute_lbl, mute_lbl.get_rect(center=(center_x + 124, controls_y + 26)))

        self.start_button.draw(self.screen)

        hint = self.font_small.render("Press ENTER or click START GAME", True, cfg.TEXT_MUTED)
        self.screen.blit(hint, hint.get_rect(center=(center_x, 472)))

    def _draw_pause_overlay(self) -> None:
        self._draw_overlay_backdrop(170)
        card = pygame.Rect(cfg.WINDOW_WIDTH // 2 - 190, 204, 380, 246)
        pygame.draw.rect(self.screen, (11, 18, 32), card, border_radius=18)
        pygame.draw.rect(self.screen, cfg.ACCENT_AMBER, card, width=2, border_radius=18)

        heading = self.font_heading.render("PAUSED", True, cfg.ACCENT_AMBER)
        self.screen.blit(heading, heading.get_rect(center=(cfg.WINDOW_WIDTH // 2, 256)))

        self.resume_button.draw(self.screen)
        self.pause_restart_button.draw(self.screen)

    def _draw_game_over_overlay(self) -> None:
        self._draw_overlay_backdrop(195)
        card = pygame.Rect(cfg.WINDOW_WIDTH // 2 - 220, 162, 440, 336)
        pygame.draw.rect(self.screen, (11, 18, 32), card, border_radius=18)
        pygame.draw.rect(self.screen, cfg.ACCENT_DANGER, card, width=2, border_radius=18)

        center_x = cfg.WINDOW_WIDTH // 2
        heading = self.font_heading.render("GAME OVER", True, cfg.ACCENT_DANGER)
        self.screen.blit(heading, heading.get_rect(center=(center_x, 214)))

        if self.new_record:
            badge = self.font_small.render("NEW HIGH SCORE!", True, cfg.ACCENT_AMBER)
            self.screen.blit(badge, badge.get_rect(center=(center_x, 250)))

        # Score stats box
        stats_rect = pygame.Rect(center_x - 160, 272, 320, 96)
        pygame.draw.rect(self.screen, (16, 26, 44), stats_rect, border_radius=12)
        pygame.draw.rect(self.screen, cfg.HUD_BORDER, stats_rect, width=1, border_radius=12)

        final_lbl = self.font_hud_label.render("FINAL SCORE", True, cfg.TEXT_MUTED)
        final_val = self.font_heading.render(str(self.score), True, cfg.SNAKE_BODY_START)
        best_lbl = self.font_hud_label.render("HIGH SCORE", True, cfg.TEXT_MUTED)
        best_val = self.font_heading.render(str(self.score_manager.high_score), True, cfg.ACCENT_AMBER)

        self.screen.blit(final_lbl, final_lbl.get_rect(center=(center_x - 78, 294)))
        self.screen.blit(final_val, final_val.get_rect(center=(center_x - 78, 332)))
        pygame.draw.line(self.screen, cfg.HUD_BORDER, (center_x, 286), (center_x, 354), 1)
        self.screen.blit(best_lbl, best_lbl.get_rect(center=(center_x + 78, 294)))
        self.screen.blit(best_val, best_val.get_rect(center=(center_x + 78, 332)))

        self.restart_button.draw(self.screen)

        hint = self.font_small.render("Press R, SPACE, or ENTER to play again", True, cfg.TEXT_MUTED)
        self.screen.blit(hint, hint.get_rect(center=(center_x, 470)))

    def _render(self) -> None:
        self.screen.fill(cfg.BG_OUTER)
        self.glow_surface.fill((0, 0, 0, 0))
        self.entity_surface.fill((0, 0, 0, 0))
        self.fx_surface.fill((0, 0, 0, 0))

        # Apply subtle screen shake immediately after collision
        shake_x, shake_y = 0, 0
        if self.shake_timer > 0:
            intensity = 6.0 * (self.shake_timer / 0.35)
            shake_x = int(random.uniform(-intensity, intensity))
            shake_y = int(random.uniform(-intensity, intensity))

        self._draw_board()

        # Interpolation alpha for silky-smooth 60 FPS snake motion
        step_interval = 1.0 / self.current_speed
        alpha = (
            min(1.0, self.move_timer / step_interval)
            if self.state == self.STATE_PLAYING
            else 1.0
        )

        # Draw food and snake glow underneath crisp foreground bodies
        clip_rect = pygame.Rect(cfg.BOARD_X, cfg.BOARD_Y, cfg.BOARD_WIDTH, cfg.BOARD_HEIGHT)
        self.screen.set_clip(clip_rect)
        self.food.draw(self.entity_surface, self.glow_surface, self.elapsed_time)
        self.snake.draw(
            self.entity_surface,
            self.glow_surface,
            alpha,
            self.food.center,
            self.elapsed_time,
            flash_red=(self.state == self.STATE_GAME_OVER),
        )
        self.screen.blit(self.glow_surface, (0, 0))
        self.screen.blit(self.entity_surface, (0, 0))

        for particle in self.particles:
            particle.draw(self.fx_surface)
        self.screen.blit(self.fx_surface, (0, 0))

        for popup in self.popups:
            popup.draw(self.screen, self.font_popup)
        self.screen.set_clip(None)

        self._draw_hud()

        if shake_x or shake_y:
            snapshot = self.screen.copy()
            self.screen.fill(cfg.BG_OUTER)
            self.screen.blit(snapshot, (shake_x, shake_y))

        if self.state == self.STATE_START:
            self._draw_start_overlay()
        elif self.state == self.STATE_PAUSED:
            self._draw_pause_overlay()
        elif self.state == self.STATE_GAME_OVER:
            self._draw_game_over_overlay()

        pygame.display.flip()

    def run(self) -> None:
        """Main loop running smoothly at 60 FPS."""
        while self.running:
            dt = min(0.05, self.clock.tick(cfg.FPS) / 1000.0)
            self._handle_events()
            self._update(dt)
            self._render()

        pygame.quit()
