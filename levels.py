"""Level definitions and layout parser."""
from __future__ import annotations
from entities import Brick
from config import BRICK_WIDTH, BRICK_POINTS

# Level definitions: list of strings where each char = one brick slot
# '.': empty, '1'-'3': brick hp, 'X': unbreakable
LEVEL_LAYOUTS: list[list[str]] = [
    # Level 1 — simple rows
    [
        "............",
        ".1111111111.",
        ".1111111111.",
        ".2222222222.",
        ".2222222222.",
        "............",
    ],
    # Level 2 — mixed strength pyramid-ish
    [
        "............",
        ".1111111111.",
        ".2222222222.",
        ".3333333333.",
        ".2222222222.",
        ".1111111111.",
    ],
    # Level 3 — strong with unbreakables
    [
        ".X1X1X1X1X1X.",
        ".2333333333X.",
        ".3333333333X.",
        ".3333333333X.",
        ".2222222222X.",
        ".1111111111X.",
        ".X1X1X1X1X1X.",
    ],
]


def parse_level(
    layout: list[str],
    playfield_left: int,
    playfield_top: int,
    playfield_width: int,
) -> list[Brick]:
    """
    Parse a level layout into a list of Brick objects.
    Bricks are centered horizontally within the playfield.
    """
    bricks: list[Brick] = []
    if not layout:
        return bricks

    max_cols = max(len(row) for row in layout)
    total_width = max_cols * BRICK_WIDTH
    start_x = playfield_left + max(0, (playfield_width - total_width) // 2)
    start_y = playfield_top + 1  # one row below top wall

    for row_idx, row in enumerate(layout):
        y = start_y + row_idx
        for col_idx, ch in enumerate(row):
            if ch == '.' or ch == ' ':
                continue
            x = start_x + col_idx * BRICK_WIDTH
            if ch == 'X':
                hp = -1
                max_hp = -1
                points = 0
            else:
                hp = int(ch)
                max_hp = hp
                points = BRICK_POINTS.get(hp, 50)
            bricks.append(Brick(x=x, y=y, width=BRICK_WIDTH,
                                hp=hp, max_hp=max_hp, points=points))
    return bricks


def count_breakable(bricks: list[Brick]) -> int:
    """Count how many breakable bricks remain."""
    return sum(1 for b in bricks if b.alive and not b.unbreakable)
