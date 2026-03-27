"""Unit tests for pure functions."""
import math
import unittest

from entities import Ball, Brick, Paddle
from physics import (
    normalize_velocity, enforce_min_vy,
    paddle_reflect, wall_collide_x, wall_collide_y_top, brick_collide,
)
from levels import parse_level, count_breakable, LEVEL_LAYOUTS
from config import BALL_SPEED, MIN_VY_FRACTION, BRICK_WIDTH, BRICK_POINTS


class TestNormalizeVelocity(unittest.TestCase):
    def test_preserves_magnitude(self):
        vx, vy = normalize_velocity(3.0, 4.0, 10.0)
        self.assertAlmostEqual(math.hypot(vx, vy), 10.0, places=9)

    def test_scales_up(self):
        vx, vy = normalize_velocity(1.0, 0.0, 5.0)
        self.assertAlmostEqual(vx, 5.0)
        self.assertAlmostEqual(vy, 0.0)

    def test_scales_down(self):
        vx, vy = normalize_velocity(100.0, 0.0, 10.0)
        self.assertAlmostEqual(vx, 10.0)
        self.assertAlmostEqual(vy, 0.0)

    def test_zero_vector_returns_upward(self):
        vx, vy = normalize_velocity(0.0, 0.0, 10.0)
        self.assertEqual(vx, 0.0)
        self.assertEqual(vy, -10.0)

    def test_diagonal(self):
        vx, vy = normalize_velocity(1.0, 1.0, math.sqrt(2))
        self.assertAlmostEqual(vx, 1.0, places=9)
        self.assertAlmostEqual(vy, 1.0, places=9)


class TestEnforceMinVy(unittest.TestCase):
    def _check(self, vx, vy, speed):
        nvx, nvy = enforce_min_vy(vx, vy, speed)
        self.assertGreaterEqual(abs(nvy), speed * MIN_VY_FRACTION - 1e-9)
        self.assertAlmostEqual(math.hypot(nvx, nvy), speed, places=6)

    def test_vy_too_small_negative(self):
        # vy very close to 0, going up
        self._check(18.0, -0.1, 18.0)

    def test_vy_too_small_positive(self):
        # vy very close to 0, going down
        self._check(18.0, 0.1, 18.0)

    def test_vy_already_sufficient(self):
        speed = 18.0
        vx, vy = enforce_min_vy(0.0, -speed, speed)
        self.assertAlmostEqual(vx, 0.0)
        self.assertAlmostEqual(vy, -speed)

    def test_preserves_vx_sign_positive(self):
        vx, vy = enforce_min_vy(10.0, -0.1, 18.0)
        self.assertGreater(vx, 0)

    def test_preserves_vx_sign_negative(self):
        vx, vy = enforce_min_vy(-10.0, -0.1, 18.0)
        self.assertLess(vx, 0)


class TestPaddleReflect(unittest.TestCase):
    def _make_paddle(self, x=30.0, width=9):
        return Paddle(x=x, y=20, width=width, speed=25.0)

    def test_center_hit_goes_straight_up(self):
        paddle = self._make_paddle()
        vx, vy = paddle_reflect(paddle.center, paddle, BALL_SPEED)
        self.assertAlmostEqual(vx, 0.0, places=5)
        self.assertLess(vy, 0)

    def test_right_edge_goes_right(self):
        paddle = self._make_paddle()
        vx, vy = paddle_reflect(paddle.x + paddle.width, paddle, BALL_SPEED)
        self.assertGreater(vx, 0)
        self.assertLess(vy, 0)

    def test_left_edge_goes_left(self):
        paddle = self._make_paddle()
        vx, vy = paddle_reflect(paddle.x, paddle, BALL_SPEED)
        self.assertLess(vx, 0)
        self.assertLess(vy, 0)

    def test_magnitude_equals_speed(self):
        paddle = self._make_paddle()
        for x_offset in (-1.0, 0.0, 1.0, 2.0, -2.0):
            vx, vy = paddle_reflect(paddle.center + x_offset, paddle, BALL_SPEED)
            self.assertAlmostEqual(math.hypot(vx, vy), BALL_SPEED, places=6)

    def test_beyond_edge_clamped(self):
        paddle = self._make_paddle()
        # Ball far outside edge — should be clamped to max angle, not crash
        vx, vy = paddle_reflect(paddle.x + paddle.width * 3, paddle, BALL_SPEED)
        self.assertAlmostEqual(math.hypot(vx, vy), BALL_SPEED, places=6)
        self.assertLess(vy, 0)

    def test_vy_always_upward(self):
        paddle = self._make_paddle()
        for x in [paddle.x, paddle.center, paddle.x + paddle.width - 0.01]:
            _, vy = paddle_reflect(x, paddle, BALL_SPEED)
            self.assertLess(vy, 0, f"vy should be negative (upward) at x={x}")


class TestWallCollision(unittest.TestCase):
    def test_left_wall_bounces_right(self):
        ball = Ball(x=0.5, y=10.0, vx=-5.0, vy=-5.0)
        hit = wall_collide_x(ball, 1, 78)
        self.assertTrue(hit)
        self.assertGreaterEqual(ball.vx, 0)
        self.assertGreaterEqual(ball.x, 1)

    def test_right_wall_bounces_left(self):
        ball = Ball(x=78.5, y=10.0, vx=5.0, vy=-5.0)
        hit = wall_collide_x(ball, 1, 78)
        self.assertTrue(hit)
        self.assertLessEqual(ball.vx, 0)
        self.assertLessEqual(ball.x, 78)

    def test_no_wall_hit(self):
        ball = Ball(x=40.0, y=10.0, vx=3.0, vy=-3.0)
        hit = wall_collide_x(ball, 1, 78)
        self.assertFalse(hit)
        self.assertAlmostEqual(ball.x, 40.0)

    def test_top_wall_bounces_down(self):
        ball = Ball(x=40.0, y=2.0, vx=0.0, vy=-5.0)
        hit = wall_collide_y_top(ball, 3)
        self.assertTrue(hit)
        self.assertGreaterEqual(ball.vy, 0)
        self.assertGreaterEqual(ball.y, 3)

    def test_top_wall_no_hit(self):
        ball = Ball(x=40.0, y=10.0, vx=0.0, vy=-5.0)
        hit = wall_collide_y_top(ball, 3)
        self.assertFalse(hit)
        self.assertAlmostEqual(ball.y, 10.0)


class TestBrickCollide(unittest.TestCase):
    def _make_brick(self, hp=1, x=10, y=5):
        return Brick(x=x, y=y, width=BRICK_WIDTH, hp=hp, max_hp=hp,
                     points=BRICK_POINTS.get(hp, 50))

    def test_no_collision_far_away(self):
        brick = self._make_brick()
        ball = Ball(x=50.0, y=15.0, vx=0.0, vy=5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertFalse(hit)
        self.assertEqual(pts, 0)

    def test_collision_top_bounces_up(self):
        brick = self._make_brick(hp=1, x=10, y=5)
        # Ball just above brick, moving downward into it
        ball = Ball(x=12.0, y=4.6, vx=0.0, vy=5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertTrue(hit)
        self.assertEqual(pts, BRICK_POINTS[1])  # destroyed
        self.assertFalse(brick.alive)

    def test_collision_bottom_bounces_down(self):
        brick = self._make_brick(hp=1, x=10, y=5)
        # Ball just below brick, moving upward
        ball = Ball(x=12.0, y=5.4, vx=0.0, vy=-5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertTrue(hit)
        self.assertGreaterEqual(ball.vy, 0)

    def test_multi_hp_brick_not_destroyed_on_first_hit(self):
        brick = self._make_brick(hp=2, x=10, y=5)
        ball = Ball(x=12.0, y=4.6, vx=0.0, vy=5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertTrue(hit)
        self.assertEqual(pts, 0)   # not destroyed yet
        self.assertTrue(brick.alive)
        self.assertEqual(brick.hp, 1)

    def test_multi_hp_brick_destroyed_on_second_hit(self):
        brick = self._make_brick(hp=2, x=10, y=5)
        brick.hp = 1  # simulate first hit already done
        ball = Ball(x=12.0, y=4.6, vx=0.0, vy=5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertTrue(hit)
        self.assertEqual(pts, BRICK_POINTS[2])
        self.assertFalse(brick.alive)

    def test_unbreakable_brick_returns_zero_points(self):
        brick = Brick(x=10, y=5, width=BRICK_WIDTH, hp=-1, max_hp=-1, points=0)
        ball = Ball(x=12.0, y=4.6, vx=0.0, vy=5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertTrue(hit)
        self.assertEqual(pts, 0)
        self.assertTrue(brick.alive)  # unbreakable stays alive

    def test_speed_preserved_after_collision(self):
        brick = self._make_brick(hp=3, x=10, y=5)
        ball = Ball(x=12.0, y=4.6, vx=3.0, vy=5.0)
        hit, pts = brick_collide(ball, brick, BALL_SPEED)
        self.assertTrue(hit)
        self.assertAlmostEqual(math.hypot(ball.vx, ball.vy), BALL_SPEED, places=5)


class TestParseLevelAndCountBreakable(unittest.TestCase):
    def test_level1_brick_count(self):
        layout = LEVEL_LAYOUTS[0]
        # Row ". 1111111111 ." = 10 bricks per row, 4 rows of bricks
        bricks = parse_level(layout, playfield_left=1, playfield_top=3, playfield_width=78)
        breakable = [b for b in bricks if not b.unbreakable]
        self.assertEqual(len(breakable), 40)  # 4 rows x 10 columns

    def test_count_breakable(self):
        layout = LEVEL_LAYOUTS[0]
        bricks = parse_level(layout, 1, 3, 78)
        count = count_breakable(bricks)
        self.assertEqual(count, 40)

    def test_count_breakable_after_some_destroyed(self):
        layout = LEVEL_LAYOUTS[0]
        bricks = parse_level(layout, 1, 3, 78)
        # Simulate destroying first 5 bricks
        for b in bricks[:5]:
            b.hp = 0
        count = count_breakable(bricks)
        self.assertEqual(count, 35)

    def test_level3_has_unbreakable(self):
        layout = LEVEL_LAYOUTS[2]
        bricks = parse_level(layout, 1, 3, 78)
        unbreakable = [b for b in bricks if b.unbreakable]
        self.assertGreater(len(unbreakable), 0)

    def test_brick_positions_within_playfield(self):
        layout = LEVEL_LAYOUTS[0]
        bricks = parse_level(layout, 1, 3, 78)
        for b in bricks:
            self.assertGreaterEqual(b.x, 1, f"brick x={b.x} out of left bound")
            self.assertGreater(b.y, 3, f"brick y={b.y} at or above top")

    def test_empty_layout_returns_empty(self):
        bricks = parse_level([], 1, 3, 78)
        self.assertEqual(bricks, [])

    def test_brick_width_correct(self):
        layout = LEVEL_LAYOUTS[0]
        bricks = parse_level(layout, 1, 3, 78)
        for b in bricks:
            self.assertEqual(b.width, BRICK_WIDTH)


class TestBrickHit(unittest.TestCase):
    def test_hp1_brick_returns_points_on_hit(self):
        b = Brick(x=0, y=0, width=6, hp=1, max_hp=1, points=50)
        pts = b.hit()
        self.assertEqual(pts, 50)
        self.assertFalse(b.alive)

    def test_hp2_brick_first_hit_returns_zero(self):
        b = Brick(x=0, y=0, width=6, hp=2, max_hp=2, points=100)
        pts = b.hit()
        self.assertEqual(pts, 0)
        self.assertTrue(b.alive)
        self.assertEqual(b.hp, 1)

    def test_hp2_brick_second_hit_returns_points(self):
        b = Brick(x=0, y=0, width=6, hp=2, max_hp=2, points=100)
        b.hit()
        pts = b.hit()
        self.assertEqual(pts, 100)
        self.assertFalse(b.alive)

    def test_hp3_brick_needs_three_hits(self):
        b = Brick(x=0, y=0, width=6, hp=3, max_hp=3, points=150)
        self.assertEqual(b.hit(), 0)
        self.assertEqual(b.hit(), 0)
        pts = b.hit()
        self.assertEqual(pts, 150)
        self.assertFalse(b.alive)

    def test_unbreakable_hit_returns_zero_and_stays_alive(self):
        b = Brick(x=0, y=0, width=6, hp=-1, max_hp=-1, points=0)
        pts = b.hit()
        self.assertEqual(pts, 0)
        self.assertTrue(b.alive)
        self.assertTrue(b.unbreakable)


if __name__ == "__main__":
    unittest.main()
