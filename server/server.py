#server/server.py
import asyncio
import json
import random
import threading
import time
from .game_state import GameState, Snake
from .game_loop import GameLoop
from .utils import DIRS, clamp_pos, random_free_position
from .constants import GRID_W, GRID_H, TICK_RATE, MAX_PLAYERS


class SnakeServer:
    def __init__(self, host='0.0.0.0', port=9999):
        self.host = host
        self.port = port
        self.lock = threading.RLock()
        self.state = GameState(width=GRID_W, height=GRID_H)
        self.clients: dict[str, asyncio.StreamWriter] = {}
        self.server = None
        self.gameloop = GameLoop(self.state, self.broadcast, tick_rate=TICK_RATE)
        self.loop = None

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        addr = writer.get_extra_info('peername')
        try:
            data = await asyncio.wait_for(reader.readline(), timeout=5.0)
        except Exception:
            writer.close()
            await writer.wait_closed()
            return

        try:
            line = data.decode().strip()
            hello = json.loads(line)
            pid = hello.get('name') or f'player_{random.randrange(1000)}'
        except Exception:
            pid = f'player_{random.randrange(1000)}'

        print(f'New connection {pid} from {addr}')

        with self.state.lock:

            if self.state.game_started:
                await self.send(writer, {
                    "type": "error",
                    "message": "Game already in progress"
                })
                await asyncio.sleep(0.1)
                print(f"Rejected {pid}: game already started.")
                writer.close()
                await writer.wait_closed()
                return
            
            if len(self.state.snakes) >= MAX_PLAYERS:
                await self.send(writer, {
                    "type": "error",
                    "message": f"Game is full ({MAX_PLAYERS} players max)"
                })
                await asyncio.sleep(0.1)  

                print(f"Rejected {pid}: game full.")
                writer.close()
                await writer.wait_closed()
                return

            pos = random_free_position(self.state.width, self.state.height,
                                       [p for s in self.state.snakes.values() for p in s.body])
            direction = random.choice(list(DIRS.values()))
            snake = Snake(pid, pos, direction=direction)
            self.state.snakes[pid] = snake
            self.state.scores[pid] = 0
            if len(self.state.food) < 3:
                self.state.add_food(3 - len(self.state.food))
            
            if len(self.state.snakes) == MAX_PLAYERS:
                self.state.game_started = True
                self.state.countdown_end_time = time.time() + 3.0
                print(f"[GAME START] {MAX_PLAYERS} players connected! Game starting...")
            else:
                print(f"[WAITING] {len(self.state.snakes)}/{MAX_PLAYERS} players connected, waiting for more...")

        with self.lock:
            self.clients[pid] = writer

        try:
            snake = self.state.snakes[pid]
            await self.send(writer, {'type':'welcome', 'payload':{
                'id':pid, 
                'spawn_pos':pos,
                'direction': snake.direction
            }})
            
            self.broadcast(json.dumps({'type':'player_joining', 'payload':{
                'id':pid, 
                'spawn_pos':pos,
                'direction': snake.direction
            }}))

            while not reader.at_eof():
                line = await reader.readline()
                if not line:
                    break
                try:
                    msg = json.loads(line.decode())
                except Exception:
                    continue

                if msg.get('type') == 'dir':
                    d = msg.get('payload')
                    if d in DIRS:
                        with self.state.lock:
                            s = self.state.snakes.get(pid)
                            if s and s.alive:
                                s.set_direction(DIRS[d])
                elif msg.get('type') == 'quit':
                    break
        except Exception as e:
            print('Client loop error', e)
        finally:
            print('Client disconnect', pid)
            with self.state.lock:
                if pid in self.state.snakes:
                    del self.state.snakes[pid]
                if pid in self.state.scores:
                    del self.state.scores[pid]
            self.broadcast(json.dumps({'type':'player_left', 'payload':{'id':pid}}))
            with self.state.lock:
                if len(self.state.snakes) < 1:
                    if self.state.game_started or self.state.countdown_end_time:
                        print(f"[SERVER] Resetting game state after disconnect (players={len(self.state.snakes)})")
                    self.state.game_started = False
                    self.state.countdown_end_time = None
                    try:
                        self.broadcast(json.dumps({'type':'state', 'payload': self.state.to_dict()}))
                    except Exception:
                        pass
            try:
                with self.lock:
                    if pid in self.clients:
                        del self.clients[pid]
            except KeyError:
                pass
            writer.close()
            await writer.wait_closed()

    async def send(self, writer: asyncio.StreamWriter, obj):
        try:
            writer.write((json.dumps(obj) + '\n').encode())
            await writer.drain()
        except Exception:
            pass

    def broadcast(self, data_str: str):
        if not self.loop:
            return

        with self.lock:
            writers = list(self.clients.items())

        for pid, writer in writers:
            try:
                self.loop.call_soon_threadsafe(
                    asyncio.create_task,
                    self._send_raw(writer, data_str)
                )
            except Exception as e:
                print("Broadcast scheduling error", e)


    async def _send_raw(self, writer: asyncio.StreamWriter, data_str: str):
        try:
            writer.write((data_str + '\n').encode())
            await writer.drain()
        except Exception:
            pass

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        self.loop = asyncio.get_running_loop()
        print(f'Server listening on {self.host}:{self.port}')
        self.gameloop.start()
        async with self.server:
            await self.server.serve_forever()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=9999)
    args = parser.parse_args()

    srv = SnakeServer(host=args.host, port=args.port)
    try:
        asyncio.run(srv.start())
    except KeyboardInterrupt:
        print('Shutting down...')
        srv.gameloop.stop()
