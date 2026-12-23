"""Central configuration constants for the Modern Neon Snake Game."""

# Window configuration (exact 800x600 size)
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
WINDOW_TITLE = "NEON SNAKE"
FPS = 60

# Playfield layout (exact integer grid alignment)
GRID_CELL_SIZE = 20
GRID_COLS = 38
GRID_ROWS = 25

BOARD_WIDTH = GRID_COLS * GRID_CELL_SIZE   # 760 px
BOARD_HEIGHT = GRID_ROWS * GRID_CELL_SIZE  # 500 px
BOARD_X = (WINDOW_WIDTH - BOARD_WIDTH) // 2  # 20 px
BOARD_Y = 80
HUD_RECT = (20, 12, 760, 56)

# Gameplay rules
POINTS_PER_FOOD = 10
INITIAL_SNAKE_LENGTH = 4
BASE_SPEED = 7.5           # Grid cells per second at score 0
SPEED_INCREMENT = 0.55     # Speed added per level
POINTS_PER_LEVEL = 50      # Every 50 points increases speed level
MAX_SPEED = 18.0           # Upper cap so the game remains playable
HIGH_SCORE_FILE = "highscore.json"

# Direction vectors (dx, dy) in grid coordinates
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

OPPOSITE_DIRECTIONS = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT,
}

# Modern dark neon color palette
BG_OUTER = (7, 11, 20)
BG_BOARD = (10, 17, 30)
BG_BOARD_ALT = (12, 20, 35)
GRID_LINE = (20, 33, 54)
GRID_DOT = (32, 52, 82)
BOARD_BORDER = (0, 230, 130)
BOARD_BORDER_DIM = (24, 62, 60)

HUD_BG = (12, 20, 36)
HUD_BORDER = (28, 48, 76)

SNAKE_HEAD = (120, 255, 176)
SNAKE_BODY_START = (0, 255, 135)
SNAKE_BODY_END = (0, 122, 68)
SNAKE_GLOW = (0, 255, 135)
SNAKE_EYE = (7, 15, 22)

FOOD_PRIMARY = (255, 51, 102)
FOOD_CORE = (255, 214, 224)
FOOD_GLOW = (255, 51, 102)

TEXT_PRIMARY = (241, 245, 249)
TEXT_MUTED = (148, 163, 184)
ACCENT_CYAN = (56, 189, 248)
ACCENT_AMBER = (251, 191, 36)
ACCENT_DANGER = (251, 113, 133)

BUTTON_BG = (16, 185, 129)
BUTTON_BG_HOVER = (52, 211, 153)
BUTTON_TEXT = (6, 24, 18)

SECONDARY_BTN_BG = (22, 34, 56)
SECONDARY_BTN_HOVER = (34, 52, 84)
