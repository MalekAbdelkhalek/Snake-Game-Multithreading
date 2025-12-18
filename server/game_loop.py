#snakegame/server/game_loop.py
import threading
import time
import json
from .utils import clamp_pos

class GameLoop(threading.Thread):
    """Boucle principale exécutée dans un thread pour appliquer les ticks du jeu."""
    def __init__(self, state, broadcast_fn, tick_rate=0.12):
        super().__init__(daemon=True)
        self.state = state
        self.broadcast = broadcast_fn  
        self.tick_rate = tick_rate
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def run(self):
        last = time.time()
        while not self._stop.is_set():
            now = time.time()
            if now - last >= self.tick_rate:
                self.tick()
                last = now
            time.sleep(0.005)

    def tick(self):
        with self.state.lock:
            if self.state.game_ended and self.state.game_ended_time is not None:
                elapsed = time.time() - self.state.game_ended_time
                should_reset = False
                
                if len(self.state.snakes) == 0:
                    print(f"[GAME RESET] All players disconnected, resetting immediately")
                    should_reset = True
                elif elapsed >= 60.0:
                    print(f"[GAME RESET] 60 seconds elapsed, resetting for new round")
                    should_reset = True
                
                if should_reset:
                    self.state.game_ended = False
                    self.state.final_scores = None
                    self.state.game_ended_time = None
                    self.state.game_started = False
                    self.state.countdown_end_time = None
                    self.state.snakes.clear()
                    self.state.scores.clear()
                    self.state.food.clear()
                    try:
                        payload = json.dumps({'type':'state', 'payload': self.state.to_dict()})
                        self.broadcast(payload)
                    except Exception as e:
                        print('Broadcast error', e)
                    return
            
            if self.state.game_ended:
                try:
                    payload = json.dumps({'type':'state', 'payload': self.state.to_dict()})
                    self.broadcast(payload)
                except Exception as e:
                    print('Broadcast error', e)
                return
            
            if self.state.game_started:
                total_count = len(self.state.snakes)
                alive_count = sum(1 for s in self.state.snakes.values() if s.alive)
                if total_count < 1:
                    print(f"[GAME] Resetting game_started (players={total_count}, alive={alive_count})")
                    self.state.game_started = False
                    self.state.countdown_end_time = None
                    try:
                        payload = json.dumps({'type':'state', 'payload': self.state.to_dict()})
                        self.broadcast(payload)
                    except Exception as e:
                        print('Broadcast error', e)
                    return
            if not self.state.game_started:
                try:
                    payload = json.dumps({'type':'state', 'payload': self.state.to_dict()})
                    self.broadcast(payload)
                except Exception as e:
                    print('Broadcast error', e)
                return
            
            is_countdown_active = (self.state.countdown_end_time is not None and 
                                  time.time() < self.state.countdown_end_time)
            
            if self.state.countdown_end_time is not None and time.time() >= self.state.countdown_end_time:
                self.state.countdown_end_time = None
            
            if not is_countdown_active:

                for snake in self.state.snakes.values():
                    snake.changed_this_tick = False

                for pid, snake in list(self.state.snakes.items()):
                    if not snake.alive:
                        continue
                    snake.step()
                    hx, hy = clamp_pos(*snake.head(), self.state.width, self.state.height)
                    snake.body[0] = (hx, hy)


                occupied = {}
                for pid, snake in self.state.snakes.items():
                    for pos in snake.body:
                        occupied.setdefault(pos, []).append(pid)

                for pid, snake in list(self.state.snakes.items()):
                    if not snake.alive:
                        continue
                    hx = snake.head()
                    
                    if snake.body.count(hx) > 1:
                        print(f"[DEATH] Snake {pid} died at position {hx} - HIT ITSELF")
                        snake.alive = False
                        continue
                    
                    owners = occupied.get(hx, [])
                    if len(owners) > 1:
                        for owner in owners:
                            if owner == pid:
                                continue
                            print(f"[DEATH] Snake {pid} died at position {hx} - HIT SNAKE {owner}")
                            self.state.snakes[owner].alive = False
                        if len(owners) > 1:
                            print(f"[DEATH] Snake {pid} died at position {hx} - COLLISION with {len(owners)-1} other snake(s)")
                            snake.alive = False
                '''for pid, snake in self.state.snakes.items():
                    if snake.alive:
                        print(f"[DEBUG] Snake {pid} head: {snake.head()} | Food: {self.state.food}")'''

                for f in list(self.state.food):
                    for pid, snake in self.state.snakes.items():
                        if not snake.alive:
                            continue
                        if snake.head() == f:
                            print(f"[FOOD] Player {pid} ate food at {f}")  
                            snake.grow += 2
                            self.state.scores[pid] = self.state.scores.get(pid, 0) + 1
                            try:
                                self.state.food.remove(f)
                            except ValueError:
                                pass
                            self.state.add_food(1)
                alive_count = sum(1 for s in self.state.snakes.values() if s.alive)
                total_count = len(self.state.snakes)
                if total_count > 0 and alive_count == 0 and not self.state.game_ended:
                    print(f"[GAME END] All snakes dead. Final scores: {self.state.scores}")
                    self.state.game_ended = True
                    self.state.final_scores = dict(self.state.scores)
                    self.state.game_ended_time = time.time()  
                    self.state.game_started = False
                    self.state.countdown_end_time = None
                    try:
                        payload = json.dumps({'type':'state', 'payload': self.state.to_dict()})
                        self.broadcast(payload)
                    except Exception as e:
                        print('Broadcast error', e)
                    return
                

            try:
                payload = json.dumps({'type':'state', 'payload': self.state.to_dict()})
                self.broadcast(payload)
            except Exception as e:
                print('Broadcast error', e)
