#snakegame/client/input_handler.py
import pygame

# Key mapping
KEY_MAP = {
    pygame.K_UP: 'UP', pygame.K_w: 'UP', pygame.K_z: 'UP',
    pygame.K_DOWN: 'DOWN', pygame.K_s: 'DOWN',
    pygame.K_LEFT: 'LEFT', pygame.K_a: 'LEFT', pygame.K_q: 'LEFT',
    pygame.K_RIGHT: 'RIGHT', pygame.K_d: 'RIGHT'
}

def handle_events(sock, send_func, stop_event):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            stop_event.set()

        elif event.type == pygame.KEYDOWN:
            if event.key in KEY_MAP:
                direction = KEY_MAP[event.key]

                print(f"[INPUT] User pressed: {pygame.key.name(event.key)} → {direction}")

                send_func(sock, direction)
