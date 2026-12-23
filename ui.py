"""Reusable UI helpers: styled fonts, rounded buttons, and vector icons."""

import pygame

import settings as cfg


def load_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load a crisp modern sans-serif system font with a safe fallback."""
    candidates = [
        "SF Pro Display",
        "Helvetica Neue",
        "Avenir Next",
        "Arial",
        "DejaVu Sans",
    ]
    matched = pygame.font.match_font(candidates, bold=bold)
    if matched:
        return pygame.font.Font(matched, size)
    return pygame.font.Font(None, size)


class Button:
    """Rounded interactive button with hover glow and click feedback."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        font: pygame.font.Font,
        bg_color: tuple[int, int, int] = cfg.BUTTON_BG,
        hover_color: tuple[int, int, int] = cfg.BUTTON_BG_HOVER,
        text_color: tuple[int, int, int] = cfg.BUTTON_TEXT,
        border_color: tuple[int, int, int] | None = None,
        radius: int = 12,
    ) -> None:
        self.rect = rect.copy()
        self.label = label
        self.font = font
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_color = border_color
        self.radius = radius
        self.hovered = False

    def update(self, mouse_pos: tuple[int, int]) -> None:
        self.hovered = self.rect.collidepoint(mouse_pos)

    def handle_click(self, mouse_pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface) -> None:
        draw_rect = self.rect.inflate(4, 2) if self.hovered else self.rect
        color = self.hover_color if self.hovered else self.bg_color

        if self.hovered:
            glow_surface = pygame.Surface((draw_rect.width + 24, draw_rect.height + 24), pygame.SRCALPHA)
            pygame.draw.rect(
                glow_surface,
                (*color, 55),
                (12, 12, draw_rect.width, draw_rect.height),
                border_radius=self.radius + 3,
            )
            surface.blit(glow_surface, (draw_rect.x - 12, draw_rect.y - 12))

        pygame.draw.rect(surface, color, draw_rect, border_radius=self.radius)
        if self.border_color:
            pygame.draw.rect(surface, self.border_color, draw_rect, width=2, border_radius=self.radius)

        text_surf = self.font.render(self.label, True, self.text_color)
        surface.blit(text_surf, text_surf.get_rect(center=draw_rect.center))


def draw_speaker_icon(
    surface: pygame.Surface,
    center: tuple[int, int],
    color: tuple[int, int, int],
    muted: bool,
) -> None:
    """Draw a minimal crisp speaker icon (with X slash when muted)."""
    cx, cy = center
    # Speaker body and cone shifted slightly left to leave room for waves
    body = pygame.Rect(cx - 10, cy - 3, 5, 7)
    pygame.draw.rect(surface, color, body, border_radius=1)
    cone = [(cx - 6, cy - 3), (cx, cy - 8), (cx, cy + 8), (cx - 6, cy + 4)]
    pygame.draw.polygon(surface, color, cone)

    if muted:
        pygame.draw.line(surface, cfg.ACCENT_DANGER, (cx + 4, cy - 4), (cx + 11, cy + 4), 2)
        pygame.draw.line(surface, cfg.ACCENT_DANGER, (cx + 11, cy - 4), (cx + 4, cy + 4), 2)
    else:
        pygame.draw.arc(surface, color, (cx + 1, cy - 5, 6, 10), -1.0, 1.0, 2)
        pygame.draw.arc(surface, color, (cx + 4, cy - 8, 7, 16), -0.95, 0.95, 2)


def draw_key_chip(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    font: pygame.font.Font,
) -> pygame.Rect:
    """Draw a compact keyboard shortcut badge centered at pos."""
    label = font.render(text, True, cfg.TEXT_PRIMARY)
    rect = label.get_rect(center=pos).inflate(18, 10)
    pygame.draw.rect(surface, (20, 32, 54), rect, border_radius=6)
    pygame.draw.rect(surface, (52, 74, 108), rect, width=1, border_radius=6)
    surface.blit(label, label.get_rect(center=rect.center))
    return rect
