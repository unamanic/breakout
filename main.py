"""Entry point — wraps curses and runs the game loop."""
import curses
import time
from game import Game, GameState
from config import FIXED_DT, MIN_WIDTH, MIN_HEIGHT


def _main(stdscr) -> None:
    game = Game(stdscr)
    prev_time = time.perf_counter()
    dt_accum  = 0.0

    while game.state != GameState.QUIT:
        now     = time.perf_counter()
        elapsed = min(now - prev_time, 0.1)   # cap at 100 ms to avoid spiral
        prev_time = now
        dt_accum += elapsed

        game.process_input()

        while dt_accum >= FIXED_DT:
            game.update(FIXED_DT)
            dt_accum -= FIXED_DT

        game.render()

        # Sleep to target FPS
        frame_end = time.perf_counter()
        sleep_dur = FIXED_DT - (frame_end - now)
        if sleep_dur > 0.0:
            time.sleep(sleep_dur)


def main() -> None:
    curses.wrapper(_main)


if __name__ == "__main__":
    main()
