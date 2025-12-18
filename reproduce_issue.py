import sys
import os

# Add current directory to path so we can import server modules
sys.path.append(os.getcwd())

from server.game_state import GameState, Snake
from server.game_loop import GameLoop

def test_dead_snake_collision():
    # Setup state
    state = GameState(width=10, height=10)
    
    # Create two snakes
    # Snake 1: Alive, moving right towards (5, 5)
    snake1 = Snake("p1", (4, 5), direction=(1, 0))
    state.snakes["p1"] = snake1
    
    # Snake 2: Dead, body at (5, 5)
    snake2 = Snake("p2", (5, 5), direction=(1, 0))
    snake2.alive = False
    state.snakes["p2"] = snake2
    
    # Setup game loop
    # We mock broadcast to avoid networking
    def mock_broadcast(msg):
        pass
        
    loop = GameLoop(state, mock_broadcast)
    
    # Force game started so tick processes
    state.game_started = True
    state.countdown_end_time = None
    
    print(f"Before tick: Snake 1 alive={snake1.alive}, pos={snake1.head()}")
    print(f"Snake 2 alive={snake2.alive}, body={snake2.body}")
    
    # Run one tick
    # Snake 1 should move to (5, 5). 
    # If bug exists, it will collide with Snake 2 (dead) and die.
    loop.tick()
    
    print(f"After tick: Snake 1 alive={snake1.alive}, pos={snake1.head()}")
    
    if not snake1.alive:
        print("FAIL: Snake 1 died after hitting dead Snake 2")
    else:
        print("PASS: Snake 1 survived hitting dead Snake 2")

if __name__ == "__main__":
    test_dead_snake_collision()
