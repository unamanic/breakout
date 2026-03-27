"""Curses rendering functions."""
from __future__ import annotations
import curses
from entities import Paddle, Ball, Brick
from config import (
    HUD_HEIGHT, WALL_V_CHAR, WALL_H_CHAR,
    BALL_CHAR, BALL_CHAR_FALLBACK,
    PADDLE_CHAR, PADDLE_CHAR_FALLBACK,
    BRICK_CHARS, BRICK_CHARS_FALLBACK,
    CP_HUD, CP_WALL, CP_PADDLE, CP_BALL,
    CP_BRICK_1, CP_BRICK_2, CP_BRICK_3, CP_BRICK_X, CP_OVERLAY,
)

_USE_UNICODE = True  # module-level flag, set by setup_colors


def setup_colors(use_unicode: bool = True) -> None:
    global _USE_UNICODE
    _USE_UNICODE = use_unicode
    if not curses.has_colors():
        return
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(CP_HUD,     curses.COLOR_WHITE,   -1)
    curses.init_pair(CP_WALL,    curses.COLOR_CYAN,    -1)
    curses.init_pair(CP_PADDLE,  curses.COLOR_GREEN,   -1)
    curses.init_pair(CP_BALL,    curses.COLOR_YELLOW,  -1)
    curses.init_pair(CP_BRICK_1, curses.COLOR_WHITE,   -1)
    curses.init_pair(CP_BRICK_2, curses.COLOR_YELLOW,  -1)
    curses.init_pair(CP_BRICK_3, curses.COLOR_RED,     -1)
    curses.init_pair(CP_BRICK_X, curses.COLOR_MAGENTA, -1)
    curses.init_pair(CP_OVERLAY, curses.COLOR_BLACK,   curses.COLOR_WHITE)


def _color(pair_id: int) -> int:
    if curses.has_colors():
        return curses.color_pair(pair_id)
    return 0


def _safe_addstr(stdscr, y: int, x: int, text: str, attr: int = 0) -> None:
    """addstr wrapper that ignores out-of-bounds errors."""
    try:
        stdscr.addstr(y, x, text, attr)
    except curses.error:
        pass


def draw_hud(stdscr, score: int, lives: int, level: int, fps: float,
             height: int, width: int) -> None:
    attr = _color(CP_HUD) | curses.A_BOLD
    hud = (f" SCORE:{score:06d}  LIVES:{lives}  LEVEL:{level + 1}  "
           f"FPS:{fps:4.0f} ")
    _safe_addstr(stdscr, 0, 0, hud[:width - 1], attr)


def draw_walls(stdscr, left: int, right: int, top_wall_row: int,
               bottom: int, width: int) -> None:
    attr = _color(CP_WALL)
    # Top wall
    _safe_addstr(stdscr, top_wall_row, left, WALL_H_CHAR * (right - left + 1), attr)
    # Left and right walls
    for row in range(top_wall_row, bottom):
        _safe_addstr(stdscr, row, left, WALL_V_CHAR, attr)
        _safe_addstr(stdscr, row, right, WALL_V_CHAR, attr)


def draw_bricks(stdscr, bricks: list[Brick]) -> None:
    chars = BRICK_CHARS if _USE_UNICODE else BRICK_CHARS_FALLBACK
    for b in bricks:
        if not b.alive:
            continue
        if b.unbreakable:
            attr = _color(CP_BRICK_X)
            ch = chars.get(0, "X")
        else:
            if b.max_hp == 1:
                attr = _color(CP_BRICK_1)
            elif b.max_hp == 2:
                attr = _color(CP_BRICK_2)
            else:
                attr = _color(CP_BRICK_3)
            ch = chars.get(b.hp, "#")
        _safe_addstr(stdscr, b.y, b.x, ch * b.width, attr)


def draw_paddle(stdscr, paddle: Paddle) -> None:
    ch = PADDLE_CHAR if _USE_UNICODE else PADDLE_CHAR_FALLBACK
    attr = _color(CP_PADDLE) | curses.A_BOLD
    px = int(round(paddle.x))
    _safe_addstr(stdscr, paddle.y, px, ch * paddle.width, attr)


def draw_ball(stdscr, ball: Ball) -> None:
    ch = BALL_CHAR if _USE_UNICODE else BALL_CHAR_FALLBACK
    attr = _color(CP_BALL) | curses.A_BOLD
    bx = int(round(ball.x))
    by = int(round(ball.y))
    _safe_addstr(stdscr, by, bx, ch, attr)


def draw_overlay_box(stdscr, lines: list[str], height: int, width: int) -> None:
    """Draw centered overlay box with text lines."""
    attr = _color(CP_OVERLAY) | curses.A_BOLD
    box_w = max((len(l) for l in lines), default=0) + 4
    box_h = len(lines) + 2
    start_y = (height - box_h) // 2
    start_x = (width - box_w) // 2
    border = " " * box_w
    _safe_addstr(stdscr, start_y, start_x, border, attr)
    for i, line in enumerate(lines):
        text = f"  {line.center(box_w - 4)}  "
        _safe_addstr(stdscr, start_y + 1 + i, start_x, text, attr)
    _safe_addstr(stdscr, start_y + box_h - 1, start_x, border, attr)


def draw_start_screen(stdscr, height: int, width: int) -> None:
    lines = [
        "  BREAKOUT  ",
        "",
        "Press SPACE to start",
        "Arrow keys / A-D to move",
        "P to pause   Q to quit",
    ]
    draw_overlay_box(stdscr, lines, height, width)


def draw_paused(stdscr, height: int, width: int) -> None:
    draw_overlay_box(stdscr, ["  PAUSED  ", "", "Press P to continue"], height, width)


def draw_level_clear(stdscr, bonus: int, height: int, width: int) -> None:
    draw_overlay_box(stdscr, [
        "  LEVEL CLEAR!  ",
        f"Bonus: +{bonus}",
        "Loading next level...",
    ], height, width)


def draw_game_over(stdscr, score: int, won: bool, height: int, width: int) -> None:
    title = "  YOU WIN!  " if won else "  GAME OVER  "
    draw_overlay_box(stdscr, [
        title,
        f"Final Score: {score}",
        "",
        "Press SPACE to restart   Q to quit",
    ], height, width)


def draw_too_small(stdscr) -> None:
    try:
        stdscr.clear()
        stdscr.addstr(0, 0, "Please resize terminal to at least 80x24.")
    except curses.error:
        pass
