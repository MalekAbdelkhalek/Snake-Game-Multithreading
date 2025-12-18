#snakegame/server/utils.py
import random

DIRS = {
    'UP': (0, -1),
    'DOWN': (0, 1),
    'LEFT': (-1, 0),
    'RIGHT': (1, 0)
}

def clamp_pos(x, y, width, height):
    """Wrap-around positions."""
    return x % width, y % height

def random_free_position(width, height, occupied_positions):
    """Return a random position not in occupied_positions."""
    while True:
        pos = (random.randrange(width), random.randrange(height))
        if pos not in occupied_positions:
            return pos
