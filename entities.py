from dataclasses import dataclass


@dataclass
class Paddle:
    x: float        # left edge column (float for smooth movement)
    y: int          # fixed row
    width: int
    speed: float    # cells/second

    @property
    def center(self) -> float:
        return self.x + self.width / 2.0

    def clamp(self, left_bound: int, right_bound: int) -> None:
        """Keep paddle inside playfield. left_bound and right_bound are the inner edges."""
        if self.x < left_bound:
            self.x = float(left_bound)
        if self.x + self.width > right_bound:
            self.x = float(right_bound - self.width)


@dataclass
class Ball:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    stuck: bool = True   # True = glued to paddle at serve


@dataclass
class Brick:
    x: int
    y: int
    width: int
    hp: int       # -1 = unbreakable; 1-3 normal
    max_hp: int   # original hp for color grading
    points: int   # awarded when brick is destroyed (0 for unbreakable)

    @property
    def unbreakable(self) -> bool:
        return self.hp < 0

    @property
    def alive(self) -> bool:
        return self.hp != 0  # -1 (unbreakable) counts as alive

    def hit(self) -> int:
        """Damage brick. Returns points awarded (0 if still alive or unbreakable)."""
        if self.unbreakable:
            return 0
        self.hp -= 1
        return self.points if self.hp == 0 else 0
