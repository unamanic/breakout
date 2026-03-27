import math

# Screen
MIN_WIDTH  = 80
MIN_HEIGHT = 24
HUD_HEIGHT = 2   # rows at top for score/lives/level

# Paddle
PADDLE_WIDTH    = 9
PADDLE_SPEED    = 25.0   # cells/second
PADDLE_Y_OFFSET = 2      # rows above bottom of playfield

# Ball
BALL_SPEED           = 18.0  # cells/second
BALL_SPEED_INCREMENT = 0.05  # +5% per level
BALL_MAX_SPEED       = 36.0
MIN_VY_FRACTION      = 0.35  # |vy| >= speed * this

# Bricks
BRICK_WIDTH  = 6
BRICK_HEIGHT = 1
BRICK_POINTS = {1: 50, 2: 100, 3: 150}  # per hp type

# Physics
MAX_BOUNCE_ANGLE = 60.0  # degrees from vertical for max paddle offset

# Game
INITIAL_LIVES     = 3
LEVEL_CLEAR_BONUS = 500  # points per remaining life

# Timing
TARGET_FPS = 60
FIXED_DT   = 1.0 / TARGET_FPS

# Characters
BALL_CHAR            = "●"
BALL_CHAR_FALLBACK   = "o"
PADDLE_CHAR          = "═"
PADDLE_CHAR_FALLBACK = "="
BRICK_CHARS          = {1: "▒", 2: "▓", 3: "█", 0: "▪"}  # 0=unbreakable
BRICK_CHARS_FALLBACK = {1: "#", 2: "%", 3: "@", 0: "X"}
WALL_V_CHAR  = "|"
WALL_H_CHAR  = "-"

# Color pair IDs
CP_HUD     = 1
CP_WALL    = 2
CP_PADDLE  = 3
CP_BALL    = 4
CP_BRICK_1 = 5
CP_BRICK_2 = 6
CP_BRICK_3 = 7
CP_BRICK_X = 8
CP_OVERLAY = 9
