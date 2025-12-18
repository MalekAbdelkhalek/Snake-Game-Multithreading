#snakegame/client/utils.py
from .constants import PALETTE

def lerp(a, b, alpha):
    return a * (1 - alpha) + b * alpha
