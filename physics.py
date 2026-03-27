"""Pure helper functions for collision and physics."""
from __future__ import annotations
import math
from entities import Ball, Brick, Paddle
from config import MAX_BOUNCE_ANGLE, MIN_VY_FRACTION


def normalize_velocity(vx: float, vy: float, speed: float) -> tuple[float, float]:
    """Scale (vx, vy) so magnitude == speed."""
    mag = math.hypot(vx, vy)
    if mag == 0.0:
        return 0.0, -speed
    return vx / mag * speed, vy / mag * speed


def enforce_min_vy(vx: float, vy: float, speed: float,
                   min_frac: float = MIN_VY_FRACTION) -> tuple[float, float]:
    """Ensure |vy| >= speed * min_frac to prevent endless horizontal bouncing."""
    min_vy = speed * min_frac
    if abs(vy) < min_vy:
        vy = -min_vy if vy <= 0 else min_vy
        sign = 1.0 if vx >= 0 else -1.0
        vx = sign * math.sqrt(max(0.0, speed**2 - vy**2))
    return vx, vy


def paddle_reflect(ball_x: float, paddle: Paddle, speed: float) -> tuple[float, float]:
    """Compute (vx, vy) after ball bounces off paddle with English."""
    offset = (ball_x - paddle.center) / (paddle.width / 2.0)
    offset = max(-1.0, min(1.0, offset))
    angle_rad = math.radians(offset * MAX_BOUNCE_ANGLE)
    vx = speed * math.sin(angle_rad)
    vy = -abs(speed * math.cos(angle_rad))  # always upward
    return enforce_min_vy(vx, vy, speed)


def wall_collide_x(ball: Ball, left_inner: int, right_inner: int) -> bool:
    """Bounce off left/right walls. Modifies ball in place. Returns True if hit."""
    hit = False
    if ball.x <= left_inner:
        ball.x = float(left_inner)
        ball.vx = abs(ball.vx)
        hit = True
    elif ball.x >= right_inner:
        ball.x = float(right_inner)
        ball.vx = -abs(ball.vx)
        hit = True
    return hit


def wall_collide_y_top(ball: Ball, top_inner: int) -> bool:
    """Bounce off top wall. Modifies ball in place. Returns True if hit."""
    if ball.y <= top_inner:
        ball.y = float(top_inner)
        ball.vy = abs(ball.vy)
        return True
    return False


def brick_collide(ball: Ball, brick: Brick, speed: float) -> tuple[bool, int]:
    """
    Check ball-brick collision. Modifies ball in place if hit.
    Returns (hit, points_awarded).
    hit=True means ball collided with brick (even if not destroyed).
    points_awarded>0 means brick was destroyed.

    Brick occupies rectangle [brick.x, brick.x+brick.width) x [brick.y, brick.y+1).
    We expand by 0.5 to account for the ball being a "fat point".
    """
    bx1 = brick.x - 0.5
    bx2 = brick.x + brick.width - 0.5
    by1 = brick.y - 0.5
    by2 = brick.y + 0.5

    if not (bx1 < ball.x < bx2 and by1 < ball.y < by2):
        return False, 0

    # Penetration depths in each direction
    pen_left   = ball.x - bx1
    pen_right  = bx2 - ball.x
    pen_top    = ball.y - by1
    pen_bottom = by2 - ball.y

    min_pen = min(pen_left, pen_right, pen_top, pen_bottom)

    if min_pen == pen_left:
        ball.x = bx1 - 0.1
        ball.vx = -abs(ball.vx)
    elif min_pen == pen_right:
        ball.x = bx2 + 0.1
        ball.vx = abs(ball.vx)
    elif min_pen == pen_top:
        ball.y = by1 - 0.1
        ball.vy = -abs(ball.vy)
    else:  # pen_bottom
        ball.y = by2 + 0.1
        ball.vy = abs(ball.vy)

    ball.vx, ball.vy = normalize_velocity(ball.vx, ball.vy, speed)
    return True, brick.hit()
