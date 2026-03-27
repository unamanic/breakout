"""Game state machine and update logic."""
from __future__ import annotations
import curses
import math
import random
import time
from enum import Enum, auto

from entities import Paddle, Ball, Brick
from physics import (
    normalize_velocity, enforce_min_vy,
    paddle_reflect, wall_collide_x, wall_collide_y_top, brick_collide,
)
from levels import LEVEL_LAYOUTS, parse_level, count_breakable
from render import (
    setup_colors, draw_hud, draw_walls, draw_bricks, draw_paddle, draw_ball,
    draw_overlay_box, draw_start_screen, draw_paused, draw_level_clear,
    draw_game_over, draw_too_small,
)
from config import (
    HUD_HEIGHT, PADDLE_WIDTH, PADDLE_SPEED, PADDLE_Y_OFFSET,
    BALL_SPEED, BALL_SPEED_INCREMENT, BALL_MAX_SPEED, MIN_VY_FRACTION,
    INITIAL_LIVES, LEVEL_CLEAR_BONUS, FIXED_DT, TARGET_FPS,
    MIN_WIDTH, MIN_HEIGHT,
)


class GameState(Enum):
    START_MENU  = auto()
    SERVE       = auto()
    PLAYING     = auto()
    PAUSED      = auto()
    LEVEL_CLEAR = auto()
    GAME_OVER   = auto()
    QUIT        = auto()


KEY_HELD_THRESHOLD = 0.15  # seconds — treat key as "held" within this window


class Game:
    def __init__(self, stdscr) -> None:
        self.stdscr = stdscr
        self._game_won = False
        self._level_clear_bonus = 0
        self._setup_terminal()
        self._reset_game()
        self.state = GameState.START_MENU
        self._key_time: dict[int, float] = {}
        self._fps = 0.0
        self._frame_count = 0
        self._fps_timer = time.perf_counter()
        self._level_clear_timer = 0.0

    # ── Terminal setup ──────────────────────────────────────────────────

    def _setup_terminal(self) -> None:
        self.stdscr.nodelay(True)
        self.stdscr.keypad(True)
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        try:
            setup_colors()
            self._use_unicode = True
        except Exception:
            self._use_unicode = False

    # ── Initialization ──────────────────────────────────────────────────

    def _reset_game(self) -> None:
        self.score     = 0
        self.lives     = INITIAL_LIVES
        self.level_idx = 0
        self._game_won = False
        self._level_clear_bonus = 0
        self._load_level()

    def _load_level(self) -> None:
        h, w = self.stdscr.getmaxyx()
        self._height = h
        self._width  = w

        # Playfield bounds (inside walls)
        self._left   = 0               # wall column
        self._right  = w - 1           # wall column
        self._top    = HUD_HEIGHT       # top wall row
        self._bottom = h - 1           # death row (below this = life lost)

        inner_left  = self._left + 1   # first playable column
        inner_right = self._right - 1  # last playable column
        inner_top   = self._top + 1    # first playable row

        self.paddle = Paddle(
            x     = (inner_left + inner_right - PADDLE_WIDTH) / 2,
            y     = h - PADDLE_Y_OFFSET - 1,
            width = PADDLE_WIDTH,
            speed = PADDLE_SPEED,
        )

        # Ball speed increases each level
        lvl_speed = min(
            BALL_SPEED * (1 + BALL_SPEED_INCREMENT * self.level_idx),
            BALL_MAX_SPEED,
        )
        self._ball_speed = lvl_speed

        self.ball = Ball(x=0.0, y=0.0, stuck=True)
        self._reset_ball()

        playfield_w = inner_right - inner_left + 1
        layout = LEVEL_LAYOUTS[self.level_idx % len(LEVEL_LAYOUTS)]
        self.bricks = parse_level(layout, inner_left, inner_top, playfield_w)
        self._bricks_remaining = count_breakable(self.bricks)

    def _reset_ball(self) -> None:
        """Place ball on paddle center, ready to serve."""
        self.ball.x     = self.paddle.x + self.paddle.width / 2.0
        self.ball.y     = float(self.paddle.y - 1)
        self.ball.vx    = 0.0
        self.ball.vy    = 0.0
        self.ball.stuck = True

    def _launch_ball(self) -> None:
        angle_deg = random.uniform(-25.0, 25.0)
        angle_rad = math.radians(angle_deg)
        spd = self._ball_speed
        self.ball.vx = spd * math.sin(angle_rad)
        self.ball.vy = -abs(spd * math.cos(angle_rad))
        self.ball.vx, self.ball.vy = enforce_min_vy(
            self.ball.vx, self.ball.vy, spd
        )
        self.ball.stuck = False

    # ── Input ───────────────────────────────────────────────────────────

    def process_input(self) -> None:
        while True:
            key = self.stdscr.getch()
            if key == -1:
                break
            self._key_time[key] = time.perf_counter()
            self._handle_key(key)

    def _handle_key(self, key: int) -> None:
        if key in (ord('q'), ord('Q'), 27):  # Q or Esc
            self.state = GameState.QUIT
            return

        if self.state == GameState.START_MENU:
            if key == ord(' '):
                self.state = GameState.SERVE

        elif self.state == GameState.SERVE:
            if key == ord(' '):
                self._launch_ball()
                self.state = GameState.PLAYING

        elif self.state == GameState.PLAYING:
            if key in (ord('p'), ord('P')):
                self.state = GameState.PAUSED
            elif key in (ord('r'), ord('R')):
                self._load_level()
                self.state = GameState.SERVE

        elif self.state == GameState.PAUSED:
            if key in (ord('p'), ord('P')):
                self.state = GameState.PLAYING

        elif self.state == GameState.GAME_OVER:
            if key == ord(' '):
                self._reset_game()
                self.state = GameState.SERVE

    def _key_held(self, *keys: int) -> bool:
        now = time.perf_counter()
        return any(now - self._key_time.get(k, 0.0) < KEY_HELD_THRESHOLD for k in keys)

    # ── Update ──────────────────────────────────────────────────────────

    def update(self, dt: float) -> None:
        # FPS tracking — runs every frame regardless of state
        self._frame_count += 1
        now = time.perf_counter()
        if now - self._fps_timer >= 1.0:
            self._fps = self._frame_count / (now - self._fps_timer)
            self._frame_count = 0
            self._fps_timer = now

        if self.state == GameState.LEVEL_CLEAR:
            self._level_clear_timer -= dt
            if self._level_clear_timer <= 0:
                self.level_idx += 1
                if self.level_idx >= len(LEVEL_LAYOUTS):
                    self._game_won = True
                    self.state = GameState.GAME_OVER
                else:
                    self._load_level()
                    self.state = GameState.SERVE
            return

        if self.state not in (GameState.PLAYING, GameState.SERVE):
            return

        inner_left  = self._left + 1
        inner_right = self._right - 1

        # Move paddle
        if self._key_held(curses.KEY_LEFT, ord('a'), ord('A')):
            self.paddle.x -= self.paddle.speed * dt
        if self._key_held(curses.KEY_RIGHT, ord('d'), ord('D')):
            self.paddle.x += self.paddle.speed * dt
        self.paddle.clamp(inner_left, inner_right)

        if self.state == GameState.SERVE:
            # Ball follows paddle center
            self.ball.x = self.paddle.center
            self.ball.y = float(self.paddle.y - 1)
            return

        # Move ball with sub-stepping to avoid tunneling
        steps = max(1, int(abs(self.ball.vx * dt) + abs(self.ball.vy * dt)) + 1)
        sub_dt = dt / steps

        for _ in range(steps):
            self.ball.x += self.ball.vx * sub_dt
            self.ball.y += self.ball.vy * sub_dt

            # Wall collisions
            wall_collide_x(self.ball, inner_left, inner_right)
            wall_collide_y_top(self.ball, self._top + 1)

            # Death check
            if self.ball.y >= self._bottom:
                self._lose_life()
                return

            # Paddle collision
            px = int(round(self.paddle.x))
            pr = px + self.paddle.width - 1
            if (int(round(self.ball.y)) == self.paddle.y
                    and px <= self.ball.x <= pr + 1
                    and self.ball.vy > 0):
                self.ball.vx, self.ball.vy = paddle_reflect(
                    self.ball.x, self.paddle, self._ball_speed
                )
                self.ball.y = float(self.paddle.y - 1)

            # Brick collisions
            for brick in self.bricks:
                if not brick.alive:
                    continue
                hit, pts = brick_collide(self.ball, brick, self._ball_speed)
                if hit:
                    self.score += pts
                    if not brick.alive and not brick.unbreakable:
                        self._bricks_remaining -= 1
                        if self._bricks_remaining <= 0:
                            bonus = self.lives * LEVEL_CLEAR_BONUS
                            self.score += bonus
                            self._level_clear_bonus = bonus
                            self.state = GameState.LEVEL_CLEAR
                            self._level_clear_timer = 2.5
                            return

    def _lose_life(self) -> None:
        self.lives -= 1
        if self.lives <= 0:
            self._game_won = False
            self.state = GameState.GAME_OVER
        else:
            self._reset_ball()
            self.state = GameState.SERVE

    # ── Render ──────────────────────────────────────────────────────────

    def render(self) -> None:
        h, w = self.stdscr.getmaxyx()

        if h < MIN_HEIGHT or w < MIN_WIDTH:
            draw_too_small(self.stdscr)
            self.stdscr.refresh()
            return

        # Refresh dimensions if terminal was resized
        if h != self._height or w != self._width:
            self._height, self._width = h, w
            self._right  = w - 1
            self._bottom = h - 1
            self.paddle.y = h - PADDLE_Y_OFFSET - 1

        self.stdscr.erase()

        if self.state == GameState.START_MENU:
            draw_start_screen(self.stdscr, h, w)
            self.stdscr.refresh()
            return

        # Always draw playfield elements
        draw_hud(self.stdscr, self.score, self.lives, self.level_idx, self._fps, h, w)
        draw_walls(self.stdscr, self._left, self._right, self._top, self._bottom, w)
        draw_bricks(self.stdscr, self.bricks)
        draw_paddle(self.stdscr, self.paddle)
        draw_ball(self.stdscr, self.ball)

        # Overlays
        if self.state == GameState.PAUSED:
            draw_paused(self.stdscr, h, w)
        elif self.state == GameState.LEVEL_CLEAR:
            draw_level_clear(self.stdscr, self._level_clear_bonus, h, w)
        elif self.state == GameState.GAME_OVER:
            draw_game_over(self.stdscr, self.score, self._game_won, h, w)
        elif self.state == GameState.SERVE:
            draw_overlay_box(self.stdscr, ["Press SPACE to launch"], h, w)

        self.stdscr.refresh()
