# client/client.py
import pygame
import socket
import json
import threading
import argparse
import time
import math
from queue import Queue, Empty

from client.constants import *
from client.network import network_reader, send_dir
from client.render import (
    draw_food, draw_snake, draw_grid_panel,
    draw_hud, draw_ping, draw_countdown, draw_spawn_square, draw_direction_arrow, draw_matrix_indexes, draw_cell_coordinates,
    draw_game_full, draw_waiting_for_players, draw_dead_snake_obstacle, draw_game_in_progress, draw_scoreboard
)
from client.input_handler import handle_events
from client.utils import lerp

def run_pygame_client(host, port, name):
    pygame.init()
    pygame.display.set_caption(f"Snake Arena — {name}")

    sock = socket.create_connection((host, port))
    sock.settimeout(0.5)
    sock.sendall((json.dumps({"name": name}) + "\n").encode())

    recv_q = Queue()
    stop_event = threading.Event()
    threading.Thread(target=network_reader, args=(sock, recv_q, stop_event), daemon=True).start()

    last_state = None
    my_id = None
    my_spawn_pos = None   
    my_spawn_direction = None   
    joining_player_spawn = None    
    joining_player_direction = None   
    countdown_start = None       
    countdown_duration = 3.0     
    is_me_joining = False  
    game_started = False  
    game_ended = False
    final_scores = None
    game_ended_time = None  

    grid_w, grid_h = 20, 15
    width_px = grid_w * CELL_SIZE + PADDING*2 + 30
    height_px = grid_h * CELL_SIZE + PADDING*2 + 60 + 20
    grid_offset_x = PADDING + 30  
    grid_offset_y = PADDING + 20  

    screen = pygame.display.set_mode((width_px, height_px), pygame.RESIZABLE)
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("Consolas", 18)
    big_font = pygame.font.SysFont("Consolas", 26, bold=True)

    smooth_cache = {}
    interp_alpha = 0.5
    last_recv = time.time()

    running = True
    while running and not stop_event.is_set():

        try:
            while True:
                msg = recv_q.get_nowait()
                #print("[DEBUG] Received message from server:", msg.get("type"))  

                if msg.get("type") == "error":
                    print("[DEBUG] Error message received from server:", msg)
                    error_msg = msg.get("message", "")
                    print("[DEBUG] Extracted error message:", error_msg)

                    lmsg = error_msg.lower()
                    if "full" in lmsg:
                        print("[DEBUG] Detected GAME FULL condition")
                        draw_game_full(screen, countdown_seconds=5)
                    elif "in progress" in lmsg or "already in progress" in lmsg or "already started" in lmsg:
                        print("[DEBUG] Detected GAME IN PROGRESS condition")
                        draw_game_in_progress(screen, countdown_seconds=5)

                    print("[DEBUG] Generic server error, closing.")
                    pygame.quit()
                    quit()



                if msg.get("type") == "welcome":
                    print("[DEBUG] Welcome message received:", msg)  
                    my_id = msg["payload"]["id"]
                    my_spawn_pos = msg["payload"].get("spawn_pos")   
                    my_spawn_direction = msg["payload"].get("direction")  
                    is_me_joining = True  
                    countdown_start = time.time()   

                elif msg.get("type") == "player_joining":
                    print("[DEBUG] Player joining message received:", msg)  
                    joining_player_spawn = msg["payload"].get("spawn_pos")  
                    joining_player_direction = msg["payload"].get("direction")  

                elif msg.get("type") == "player_left":
                    joining_player_spawn = None  
                    joining_player_direction = None 

                elif msg.get("type") == "state":
                    last_state = msg["payload"]
                    game_ended = last_state.get("game_ended", False)
                    final_scores = last_state.get("final_scores")
                    game_ended_time = last_state.get("game_ended_time")
                    game_started = last_state.get("game_started", False)

                    new_grid_w = last_state["width"]
                    new_grid_h = last_state["height"]

                    if new_grid_w != grid_w or new_grid_h != grid_h:
                        grid_w, grid_h = new_grid_w, new_grid_h
                        width_px = grid_w * CELL_SIZE + PADDING*2 + 30
                        height_px = grid_h * CELL_SIZE + PADDING*2 + 60 + 20
                        screen = pygame.display.set_mode((width_px, height_px), pygame.RESIZABLE)
                    for pid, sn in last_state["snakes"].items():
                        if pid not in smooth_cache:
                            smooth_cache[pid] = sn["body"]
                        #if not sn.get("alive", True) and pid not in death_times:
                            #death_times[pid] = time.time()

                last_recv = time.time()

        except Empty:
            pass

        handle_events(sock, send_dir, stop_event)

        screen.fill(BACKGROUND_COLOR)

        if game_ended:
            draw_scoreboard(screen, final_scores, game_ended_time)
            pygame.display.flip()
            clock.tick(FPS)
            
            if game_ended_time is not None:
                elapsed = time.time() - game_ended_time
                if elapsed >= 60.0:
                    print("[CLIENT] 60 seconds elapsed, closing...")
                    pygame.quit()
                    quit()
            
            continue

        if not game_started:
            player_count = len(last_state.get("snakes", {})) if last_state else 0
            draw_waiting_for_players(screen, player_count=player_count, max_players=4)
            pygame.display.flip()
            clock.tick(FPS)
            continue

        if last_state and last_state.get("countdown_end_time"):
            remaining = last_state.get("countdown_end_time") - time.time()

            if remaining <= 0:
                countdown_start = None  
                my_spawn_pos = None  
                joining_player_spawn = None
            else:
                if last_state:
                    panel = draw_grid_panel(grid_w, grid_h)
                    overlay = pygame.Surface((grid_w*CELL_SIZE, grid_h*CELL_SIZE), pygame.SRCALPHA)

                    draw_food(overlay, last_state.get("food", []))

                    for pid, sn in last_state["snakes"].items():
                        body = sn["body"]
                        alive = sn["alive"]
                        prev = smooth_cache.get(pid, body)
                        smooth_cache[pid] = draw_snake(overlay, body, alive, pid, prev)

                    screen.blit(panel, (grid_offset_x, grid_offset_y))
                    screen.blit(overlay, (grid_offset_x, grid_offset_y))
                    
                    draw_matrix_indexes(screen, grid_w, grid_h, grid_offset=(grid_offset_x, grid_offset_y))
                    #draw_cell_coordinates(screen, grid_w, grid_h, grid_offset=(grid_offset_x, grid_offset_y))
                    
                    for pid, sn in last_state["snakes"].items():
                        spawn_body = sn["body"]
                        if spawn_body:
                            spawn_pos = spawn_body[0] 
                            draw_spawn_square(overlay, spawn_pos)
                            direction = sn.get("direction")
                            if direction:
                                draw_direction_arrow(overlay, spawn_pos, direction)
                        screen.blit(overlay, (grid_offset_x, grid_offset_y))

                if remaining > 0.5:
                    text = str(math.ceil(remaining))
                else:
                    text = "START!"

                fade = remaining % 1
                draw_countdown(screen, text, fade)
                pygame.display.flip()
                clock.tick(FPS)
                continue

        if last_state:
            panel = draw_grid_panel(grid_w, grid_h)
            overlay = pygame.Surface((grid_w*CELL_SIZE, grid_h*CELL_SIZE), pygame.SRCALPHA)

            draw_food(overlay, last_state.get("food", []))

            #current_time = time.time()
            for pid, sn in last_state["snakes"].items():
                body = sn["body"]
                alive = sn["alive"]
                
                '''if not alive and pid in death_times:
                    time_since_death = current_time - death_times[pid]
                    if time_since_death > 3.0:
                        continue  
                    
                    alpha = max(0, int(255 * (1.0 - (time_since_death / 3.0))))'''
                
                prev = smooth_cache.get(pid, body)
                smooth_cache[pid] = draw_snake(overlay, body, alive, pid, prev)

            if joining_player_spawn and last_state.get("countdown_end_time"):
                draw_spawn_square(overlay, joining_player_spawn)
                if joining_player_direction:
                    draw_direction_arrow(overlay, joining_player_spawn, joining_player_direction)

            for pid, sn in last_state["snakes"].items():
                if not sn.get("alive", True) and sn.get("body"):
                    draw_dead_snake_obstacle(overlay, sn["body"])
            
            screen.blit(panel, (grid_offset_x, grid_offset_y))
            screen.blit(overlay, (grid_offset_x, grid_offset_y))
            
            draw_matrix_indexes(screen, grid_w, grid_h, grid_offset=(grid_offset_x, grid_offset_y))
            #draw_cell_coordinates(screen, grid_w, grid_h, grid_offset=(grid_offset_x, grid_offset_y))

            hud_y = grid_offset_y + grid_h*CELL_SIZE + 12
            draw_hud(screen, last_state["scores"], my_id, width_px, hud_y, font, big_font, snakes_state=last_state.get("snakes", {}))

            ping = int((time.time() - last_recv) * 1000)
            draw_ping(screen, ping, width_px, hud_y, font)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--name", default="player")
    args = parser.parse_args()
    run_pygame_client(args.host, args.port, args.name)
