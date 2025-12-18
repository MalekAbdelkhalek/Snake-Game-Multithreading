#snakegame/server/game_state.py
import threading
import random
from typing import Dict, List, Tuple
from .utils import DIRS

class Snake:
    """Représente un serpent"""
    def __init__(self, pid, start_pos, direction=(1,0)):
        self.id = pid
        self.body: List[Tuple[int,int]] = [start_pos]
        self.direction = direction
        self.grow = 0
        self.alive = True
        self.changed_this_tick = False 

    def head(self):
        return self.body[0]

    def set_direction(self, d):
        if (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            return
        
        if self.changed_this_tick:
            return

        self.direction = d
        self.changed_this_tick = True 

    def step(self):
        if not self.alive:
            return
        hx, hy = self.head()
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy
        self.body.insert(0, (nx, ny))
        if self.grow > 0:
            self.grow -= 1
        else:
            self.body.pop()

    def to_dict(self):
        return {'id': self.id, 'body': list(self.body), 'alive': self.alive, 'direction': self.direction}


class GameState:
    """Etat partagé du jeu - protégé par self.lock"""
    def __init__(self, width=30, height=20):
        self.width = width
        self.height = height
        self.lock = threading.RLock()
        self.snakes: Dict[str, Snake] = {}  
        self.food: List[Tuple[int,int]] = []
        self.scores: Dict[str,int] = {}
        self.countdown_end_time = None  
        self.game_started = False  
        self.game_ended = False  
        self.final_scores = None  
        self.game_ended_time = None  

    def to_dict(self):
        with self.lock:
            return {
                'width': self.width,
                'height': self.height,
                'snakes': {pid: sn.to_dict() for pid,sn in self.snakes.items()},
                'food': list(self.food),
                'scores': dict(self.scores),
                'countdown_end_time': self.countdown_end_time,
                'game_started': self.game_started,
                'game_ended': self.game_ended,
                'final_scores': dict(self.final_scores) if self.final_scores is not None else None,
                'game_ended_time': self.game_ended_time
            }

    def add_food(self, n=1):
        with self.lock:
            occupied = {(x,y) for sn in self.snakes.values() for x,y in sn.body}
            empty = [(x,y) for x in range(self.width) for y in range(self.height) if (x,y) not in occupied]
            if not empty:
                return  
            for pos in random.sample(empty, min(n, len(empty))):
                self.food.append(pos)
