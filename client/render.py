#client/render.py
import pygame
import time
import math
from .constants import CELL_SIZE, PADDING, GRID_LINE_COLOR, SCORE_BG, BACKGROUND_COLOR, GLOW_LAYERS, GLOW_ALPHA, PALETTE

# ---------- Helpers ----------

def color_for_id(pid):
    """Deterministic color choice for a player id."""
    h = 0
    for ch in pid:
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return PALETTE[h % len(PALETTE)]

def draw_glowing_rect(surface, rect, base_color, max_layers=GLOW_LAYERS, pulse=1.0):
    """
    Draw a glowing rectangle by drawing larger, semi-transparent rectangles underneath.
    pulse: multiplies alpha for pulsating effect
    """
    x, y, w, h = rect
    for i in range(max_layers, 0, -1):
        s = pygame.Surface((w + i*6, h + i*6), pygame.SRCALPHA)
        alpha = int(GLOW_ALPHA / i * pulse)
        r, g, b = base_color
        s.fill((r, g, b, alpha))
        surface.blit(s, (x - i*3, y - i*3), special_flags=pygame.BLEND_PREMULTIPLIED)
    # solid core
    pygame.draw.rect(surface, base_color, rect)

def draw_snake(surface, body, alive, pid, smooth_body, interp_alpha=0.5):
    """Draws a snake with fading tail and head highlight"""
    color = color_for_id(pid)
    base_color = color if alive else (100, 100, 100)

    new_prev = []
    for i in range(len(body)):
        px, py = smooth_body[i] if i < len(smooth_body) else body[i]
        cx, cy = body[i]
        ix, iy = cx, cy
        new_prev.append((ix, iy))
    # Draw segments with fade
    for i, (cx, cy) in enumerate(new_prev):
        alpha_scale = 1.0 - (i / len(new_prev)) * 0.5  # tail fade
        w, h = CELL_SIZE, CELL_SIZE
        offset = 2 if i == 0 else 4
        rect = (cx*CELL_SIZE + offset, cy*CELL_SIZE + offset, w - offset*2, h - offset*2)
        draw_glowing_rect(surface, rect, base_color, pulse=alpha_scale)
    return new_prev

def draw_food(surface, food_list, t=None):
    """Draw food with pulsating glow"""
    if t is None:
        t = time.time()
    pulse = 0.7 + 0.3 * (1 + math.sin(t*3))  # pulsate between 0.7-1.0
    for fx, fy in food_list:
        rect = (fx*CELL_SIZE + 4, fy*CELL_SIZE + 4, CELL_SIZE - 8, CELL_SIZE - 8)
        draw_glowing_rect(surface, rect, (255, 220, 80), pulse=pulse)

def draw_grid_panel(grid_w, grid_h):
    """Returns a panel surface with grid lines"""
    panel = pygame.Surface((grid_w*CELL_SIZE, grid_h*CELL_SIZE))
    panel.fill((14, 14, 30))
    # grid lines
    for gx in range(grid_w):
        x = gx * CELL_SIZE
        pygame.draw.line(panel, GRID_LINE_COLOR, (x,0), (x,grid_h*CELL_SIZE), 1)
    for gy in range(grid_h):
        y = gy * CELL_SIZE
        pygame.draw.line(panel, GRID_LINE_COLOR, (0,y), (grid_w*CELL_SIZE, y), 1)

    # outer border to clearly mark arena bounds
    border_color = (190, 190, 210)
    border_width = 3
    pygame.draw.rect(panel, border_color, (0, 0, grid_w*CELL_SIZE, grid_h*CELL_SIZE), border_width)

    return panel

def draw_matrix_indexes(surface, grid_w, grid_h, grid_offset=(0, 0), font_size=14):
    """Draw matrix-style row (Y) and column (X) indexes around the grid"""
    ox, oy = grid_offset
    small_font = pygame.font.SysFont("Consolas", font_size)
    index_color = (150, 150, 180)
    
    # Column indexes (X) - top of grid
    for col in range(grid_w):
        x_pos = ox + col * CELL_SIZE + CELL_SIZE // 2
        y_pos = oy - 16  # above grid
        col_text = small_font.render(str(col), True, index_color)
        surface.blit(col_text, (x_pos - col_text.get_width() // 2, y_pos))
    
    # Row indexes (Y) - left of grid
    for row in range(grid_h):
        x_pos = ox - 24  # left of grid
        y_pos = oy + row * CELL_SIZE + CELL_SIZE // 2
        row_text = small_font.render(str(row), True, index_color)
        surface.blit(row_text, (x_pos - row_text.get_width() // 2, y_pos - row_text.get_height() // 2))

def draw_cell_coordinates(surface, grid_w, grid_h, grid_offset=(0, 0), font_size=10):
    """Draw (x,y) coordinates inside each grid cell for debugging"""
    ox, oy = grid_offset
    tiny_font = pygame.font.SysFont("Consolas", font_size, bold=False)
    coord_color = (100, 120, 150)  # muted blue-gray
    
    for x in range(grid_w):
        for y in range(grid_h):
            # Format as (x,y)
            coord_text = f"({x},{y})"
            text_surf = tiny_font.render(coord_text, True, coord_color)
            
            # Position in top-left corner of cell with small padding
            cell_x = ox + x * CELL_SIZE + 2
            cell_y = oy + y * CELL_SIZE + 2
            surface.blit(text_surf, (cell_x, cell_y))

def draw_hud(surface, scores, my_id, width_px, hud_y, font, big_font, snakes_state=None):
    # background strip behind HUD
    HUD_HEIGHT = 70
    pygame.draw.rect(surface, SCORE_BG, (0, hud_y, width_px, HUD_HEIGHT))

    # title
    title = big_font.render("Snake Arena — Arcade Mode", True, (230, 230, 230))
    surface.blit(title, (PADDING, hud_y + 5))

    # Player blocks start below title
    block_y = hud_y + 30

    sorted_scores = sorted(scores.items(), key=lambda kv: -kv[1])
    x_off = PADDING

    for pid, sc in sorted_scores:

        # Player color
        col = color_for_id(pid)

        # alive or dead?
        alive = True
        if snakes_state and pid in snakes_state:
            alive = snakes_state[pid].get("alive", True)

        status_text = "ALIVE" if alive else "DEAD"
        status_color = (100, 255, 120) if alive else (255, 80, 80)

        # ---- PLAYER CARD ----
        CARD_WIDTH = 200
        CARD_HEIGHT = 34

        pygame.draw.rect(surface, (50, 50, 50), 
            (x_off, block_y, CARD_WIDTH, CARD_HEIGHT),
            border_radius=8
        )

        # color circle
        pygame.draw.circle(surface, col, (x_off + 12, block_y + CARD_HEIGHT // 2), 7)

        # name + score
        label = font.render(f"{pid[:10]}  | {sc}", True, (230, 230, 230))
        surface.blit(label, (x_off + 26, block_y + 6))

        # status badge
        badge = font.render(status_text, True, status_color)
        surface.blit(badge, (x_off + CARD_WIDTH - badge.get_width() - 8, block_y + 6))

        x_off += CARD_WIDTH + 10



def draw_ping(surface, ping, width_px, hud_y, font):
    conn_txt = font.render(f"Ping: {ping}ms", True, (180,180,180))
    surface.blit(conn_txt, (width_px - 140, hud_y + 6))

def draw_countdown(screen, text, alpha):
    """
    Enhanced countdown effect:
    - radial vignette to dim the scene
    - pulsating concentric rings
    - drop shadow + multi-layer glow for the text
    - gentle scale (pulse) animation
    """
    t = time.time()
    w, h = screen.get_size()
    center = (w // 2, h // 2)

    overlay = pygame.Surface((w, h), pygame.SRCALPHA)

    # soft vignette (concentric circles from dark to transparent)
    max_r = int(math.hypot(w, h))
    step = 36
    for i in range(0, max_r, step):
        rel = 1.0 - (i / max_r)
        a = int(160 * alpha * (rel ** 1.2))
        pygame.draw.circle(overlay, (8, 10, 18, a), center, max_r - i)

    # pulsating rings (subtle, same hue as text)
    ring_base_color = (255, 200, 100)
    for i in range(3):
        phase = t * 1.8 + i * 0.9
        r = int((60 + i * 50) * (1.0 + 0.18 * math.sin(phase)))
        a = int(90 * alpha * (1.0 - (i / 4.0)) * (0.6 + 0.4 * (0.5 + 0.5 * math.sin(phase))))
        if r > 0:
            pygame.draw.circle(overlay, (ring_base_color[0], ring_base_color[1], ring_base_color[2], a), center, r, width=3)

    # text and glow
    big_font = pygame.font.SysFont("Consolas", 120, bold=True)
    base_color = (255, 230, 120)

    # core text surface
    core = big_font.render(text, True, base_color)

    # apply a scaling pulse for a lively feel
    scale = 1.0 + 0.08 * math.sin(t * 4.0)
    sw = max(1, int(core.get_width() * scale))
    sh = max(1, int(core.get_height() * scale))
    core_s = pygame.transform.smoothscale(core, (sw, sh))

    # drop shadow
    shadow = big_font.render(text, True, (0, 0, 0))
    shadow_s = pygame.transform.smoothscale(shadow, (sw, sh))
    shadow_s.set_alpha(int(200 * alpha))
    overlay.blit(shadow_s, (center[0] - shadow_s.get_width() // 2 + 8, center[1] - shadow_s.get_height() // 2 + 10))

    # multi-layer glow: draw several tinted, blurred-esque layers
    glow_layers = 6
    for i in range(glow_layers, 0, -1):
        # create a surface slightly larger than text
        pad = i * 6
        gsurf = pygame.Surface((core_s.get_width() + pad, core_s.get_height() + pad), pygame.SRCALPHA)
        # blit the core multiple times offset by a few pixels to create a soft halo
        for ox in (-i, 0, i):
            for oy in (-i, 0, i):
                gsurf.blit(core_s, (ox + pad // 2, oy + pad // 2))
        # tint the halo and set alpha based on layer
        tint = pygame.Surface(gsurf.get_size(), pygame.SRCALPHA)
        layer_alpha = int(40 * alpha * (1.0 - (i / (glow_layers + 1))))
        tint.fill((base_color[0], base_color[1], base_color[2], layer_alpha))
        gsurf.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        overlay.blit(gsurf, (center[0] - gsurf.get_width() // 2, center[1] - gsurf.get_height() // 2), special_flags=pygame.BLEND_RGBA_ADD)

    # core (fully opaque based on alpha)
    core_s.set_alpha(int(255 * alpha))
    overlay.blit(core_s, (center[0] - core_s.get_width() // 2, center[1] - core_s.get_height() // 2))

    # small sparkle accents (two moving highlights)
    sx = int(center[0] + math.cos(t * 6.0) * (core_s.get_width() * 0.35))
    sy = int(center[1] - core_s.get_height() // 2 + math.sin(t * 8.0) * 8)
    pygame.draw.circle(overlay, (255, 255, 255, int(160 * alpha)), (sx, sy), 6)
    sx2 = int(center[0] + math.cos(t * 7.5 + 1.7) * (core_s.get_width() * 0.28))
    sy2 = int(center[1] - core_s.get_height() // 2 + math.cos(t * 6.5) * 8)
    pygame.draw.circle(overlay, (255, 240, 200, int(120 * alpha)), (sx2, sy2), 4)

    # finally blit composed overlay onto screen
    screen.blit(overlay, (0, 0))

def draw_spawn_square(surface, spawn_pos, grid_offset=(0,0)):
    """Draw a pulsating highlight on the spawn square"""
    sx, sy = spawn_pos
    ox, oy = grid_offset

    # 🔥 PRINT THE POSITION (ONLY THE FIRST TIME)
    if not hasattr(draw_spawn_square, "_printed"):
        print(f"[SPAWN SQUARE] Drawing at grid position: ({sx}, {sy})")
        print(f"[SPAWN SQUARE] Pixel rect top-left: ({sx*CELL_SIZE + ox}, {sy*CELL_SIZE + oy})")
        draw_spawn_square._printed = True

    t = time.time()
    pulse = 0.5 + 0.5 * math.sin(t * 3.0)
    rotation_phase = (t * 4) % (2 * math.pi)  # rotating effect
    
    cell_x = sx * CELL_SIZE + ox
    cell_y = sy * CELL_SIZE + oy
    center_x = cell_x + CELL_SIZE // 2
    center_y = cell_y + CELL_SIZE // 2
    
    # Multiple rotating rings for enhanced visual effect
    ring_colors = [(100, 255, 200), (150, 200, 255), (200, 255, 150)]  # cyan, blue, lime
    for ring_idx, ring_color in enumerate(ring_colors):
        ring_phase = rotation_phase + ring_idx * (2 * math.pi / 3)  # offset each ring
        ring_size = CELL_SIZE // 2 + int((CELL_SIZE // 4) * math.sin(ring_phase))
        ring_alpha = int(150 * pulse * (1 - ring_idx * 0.25))
        pygame.draw.circle(surface, (ring_color[0], ring_color[1], ring_color[2], ring_alpha), 
                          (center_x, center_y), ring_size, 2)
    
    # Outer bright frame border
    frame_color = (100, 255, 200)
    pygame.draw.rect(surface, frame_color, (cell_x, cell_y, CELL_SIZE, CELL_SIZE), 3)
    
    # Inner corner highlights (looks like a target crosshair)
    corner_size = CELL_SIZE // 8
    corner_color = (255, 255, 150)
    # Top-left corner
    pygame.draw.line(surface, corner_color, (cell_x + corner_size, cell_y), (cell_x, cell_y), 2)
    pygame.draw.line(surface, corner_color, (cell_x, cell_y + corner_size), (cell_x, cell_y), 2)
    # Top-right corner
    pygame.draw.line(surface, corner_color, (cell_x + CELL_SIZE - corner_size, cell_y), (cell_x + CELL_SIZE, cell_y), 2)
    pygame.draw.line(surface, corner_color, (cell_x + CELL_SIZE, cell_y + corner_size), (cell_x + CELL_SIZE, cell_y), 2)
    # Bottom-left corner
    pygame.draw.line(surface, corner_color, (cell_x + corner_size, cell_y + CELL_SIZE), (cell_x, cell_y + CELL_SIZE), 2)
    pygame.draw.line(surface, corner_color, (cell_x, cell_y + CELL_SIZE - corner_size), (cell_x, cell_y + CELL_SIZE), 2)
    # Bottom-right corner
    pygame.draw.line(surface, corner_color, (cell_x + CELL_SIZE - corner_size, cell_y + CELL_SIZE), (cell_x + CELL_SIZE, cell_y + CELL_SIZE), 2)
    pygame.draw.line(surface, corner_color, (cell_x + CELL_SIZE, cell_y + CELL_SIZE - corner_size), (cell_x + CELL_SIZE, cell_y + CELL_SIZE), 2)
    
    # Center dot that pulses
    dot_size = 4 + int(3 * pulse)
    pygame.draw.circle(surface, (255, 255, 200), (center_x, center_y), dot_size)


def draw_direction_arrow(surface, spawn_pos, direction, grid_offset=(0,0)):
    """Draw a direction arrow from spawn indicating where the snake is going.
    Supports multi-line arrow strings (split on \\n) and draws a glow behind them.
    """
    sx, sy = spawn_pos
    ox, oy = grid_offset

    cx = sx * CELL_SIZE + ox + CELL_SIZE // 2
    cy = sy * CELL_SIZE + oy + CELL_SIZE // 2

    # Map direction tuple to arrow (use single-character lines where you want newlines)
    arrow_map = {
        (1, 0): "→\n→\n→",   # RIGHT (vertical stack of right arrows)
        (-1, 0): "←\n←\n←",  # LEFT
        (0, 1): "↓ ↓ ↓",       # DOWN (single-line)
        (0, -1): "↑ ↑ ↑"       # UP (single-line)
    }

    arrow_char = arrow_map.get(tuple(direction), "→")

    # Pulse for alpha/glow
    t = time.time()
    pulse = 0.7 + 0.3 * math.sin(t * 3.0)

    arrow_font = pygame.font.SysFont("Consolas", 32, bold=True)

    # Split into lines and render each
    lines = arrow_char.splitlines() or [arrow_char]
    rendered_lines = [arrow_font.render(line, True, (255, 255, 100)) for line in lines]

    # compute combined surface size
    line_spacing = 2  # pixels between lines
    width = max(s.get_width() for s in rendered_lines)
    height = sum(s.get_height() for s in rendered_lines) + line_spacing * (len(rendered_lines) - 1)

    combined = pygame.Surface((width, height), pygame.SRCALPHA)
    y = 0
    for s in rendered_lines:
        combined.blit(s, ((width - s.get_width()) // 2, y))
        y += s.get_height() + line_spacing

    # Create glow effect based on combined surface size
    for i in range(3, 0, -1):
        glow_w = combined.get_width() + i * 8
        glow_h = combined.get_height() + i * 8
        glow = pygame.Surface((glow_w, glow_h), pygame.SRCALPHA)
        glow_alpha = int(60 * pulse / i)
        # Fill with a semi-transparent color (RGBA)
        glow.fill((255, 255, 100, glow_alpha))
        surface.blit(glow, (cx - glow_w // 2, cy - glow_h // 2))

    # Finally blit the combined arrow (with alpha pulse)
    combined.set_alpha(int(255 * pulse))
    surface.blit(combined, (cx - combined.get_width() // 2, cy - combined.get_height() // 2))

def draw_game_full(screen, countdown_seconds=5):
    """
    Display a 'GAME FULL' message with a countdown and then quit.
    """
    font_big = pygame.font.SysFont("Consolas", 48)
    font_small = pygame.font.SysFont("Consolas", 28)

    for remaining in range(countdown_seconds, 0, -1):
        screen.fill((10, 10, 20))

        text1 = font_big.render("GAME FULL", True, (255, 80, 80))
        text2 = font_small.render(f"Closing in {remaining}...", True, (200, 200, 200))

        screen.blit(text1, (screen.get_width() // 2 - text1.get_width() // 2,
                            screen.get_height() // 2 - 40))
        screen.blit(text2, (screen.get_width() // 2 - text2.get_width() // 2,
                            screen.get_height() // 2 + 20))

        pygame.display.flip()
        pygame.time.delay(1000)  # wait 1 second

    pygame.quit()
    quit()


def draw_game_in_progress(screen, countdown_seconds=5):
    """Display a 'GAME IN PROGRESS' message with a short countdown then quit."""
    font_big = pygame.font.SysFont("Consolas", 48)
    font_small = pygame.font.SysFont("Consolas", 28)

    for remaining in range(countdown_seconds, 0, -1):
        screen.fill((10, 10, 20))

        text1 = font_big.render("GAME IN PROGRESS", True, (255, 200, 80))
        text2 = font_small.render(f"Please try again later ({remaining})", True, (200, 200, 200))

        screen.blit(text1, (screen.get_width() // 2 - text1.get_width() // 2,
                            screen.get_height() // 2 - 40))
        screen.blit(text2, (screen.get_width() // 2 - text2.get_width() // 2,
                            screen.get_height() // 2 + 20))

        pygame.display.flip()
        pygame.time.delay(1000)  # wait 1 second

    pygame.quit()
    quit()


def draw_scoreboard(screen, final_scores, game_ended_time=None):
    """Display a centered scoreboard with players and their final scores, with winner banner and countdown."""
    w, h = screen.get_size()
    screen.fill((8, 8, 18))

    title_font = pygame.font.SysFont("Consolas", 64, bold=True)
    entry_font = pygame.font.SysFont("Consolas", 28)
    small_font = pygame.font.SysFont("Consolas", 18)
    countdown_font = pygame.font.SysFont("Consolas", 36, bold=True)
    winner_font = pygame.font.SysFont("Consolas", 56, bold=True)

    title = title_font.render("GAME OVER", True, (255, 220, 120))
    subtitle = small_font.render("Final scores", True, (200, 200, 200))

    box_w = min(600, w - 120)
    box_h = min(450, h - 160)
    box_x = (w - box_w) // 2
    box_y = (h - box_h) // 2

    # background panel
    pygame.draw.rect(screen, (24, 24, 40), (box_x, box_y, box_w, box_h), border_radius=12)
    pygame.draw.rect(screen, (80, 80, 120), (box_x+2, box_y+2, box_w-4, box_h-4), 2, border_radius=10)

    screen.blit(title, (w//2 - title.get_width()//2, box_y + 20))
    screen.blit(subtitle, (w//2 - subtitle.get_width()//2, box_y + 100))

    # list scores sorted descending
    items = sorted((final_scores or {}).items(), key=lambda kv: -kv[1])
    start_y = box_y + 150
    x_left = box_x + 40

    if not items:
        no_txt = entry_font.render("No players recorded.", True, (200,200,200))
        screen.blit(no_txt, (w//2 - no_txt.get_width()//2, start_y))
    else:
        # Determine top score and winners
        top_score = items[0][1]
        winners = [pid for pid, sc in items if sc == top_score]

        # ---- Banner (winner or tie) ----
        if len(winners) == 1:
            # Single winner banner
            winner_name = winners[0][:18]
            winner_txt = winner_font.render(
                f"🏆 {winner_name} WINS! 🏆",
                True,
                (255, 215, 0)
            )
            screen.blit(
                winner_txt,
                (w // 2 - winner_txt.get_width() // 2, box_y + box_h - 120)
            )
        else:
            # Tie banner
            tie_names = ", ".join(p[:18] for p in winners)
            tie_txt = winner_font.render(
                f"🤝 TIE! {tie_names} ({top_score} pts)",
                True,
                (255, 200, 80)
            )
            screen.blit(
                tie_txt,
                (w // 2 - tie_txt.get_width() // 2, box_y + box_h - 120)
            )

        # ---- Render leaderboard entries ----
        prev_score = None
        for idx, (pid, score) in enumerate(items):
            # Rank handling with ties (1,1,3...)
            if idx == 0 or score != prev_score:
                display_rank = idx + 1
            prev_score = score

            name = pid[:18]

            # Highlight winners (single or tied)
            if pid in winners:
                color = (255, 215, 0)  # gold
            else:
                color = (230, 230, 230)

            entry = entry_font.render(
                f"{display_rank}. {name} — {score}",
                True,
                color
            )
            screen.blit(entry, (x_left, start_y + idx * 36))


        # Calculate countdown (60s from game_ended_time)
        remaining = 60
        if game_ended_time is not None:
            elapsed = time.time() - game_ended_time
            remaining = max(0, 60 - int(elapsed))

        # Show countdown with color gradient (green -> yellow -> red)
        countdown_color = (100, 255, 100)  # green by default
        if remaining <= 10:
            # red for last 10 seconds
            countdown_color = (255, 100, 100)
        elif remaining <= 30:
            # yellow for 10-30 seconds
            countdown_color = (255, 220, 100)

        countdown_txt = countdown_font.render(f"Closing in {remaining}s", True, countdown_color)
        screen.blit(countdown_txt, (w//2 - countdown_txt.get_width()//2, box_y + box_h - 30))



def draw_waiting_for_players(screen, player_count=None, max_players=2):
    """Display a 'Waiting for Players' message with pulsating animation and player count."""
    w, h = screen.get_size()
    screen.fill((10, 10, 20))
    
    # Pulsating effect
    t = time.time()
    pulse = 0.6 + 0.4 * math.sin(t * 2.0)
    
    font_big = pygame.font.SysFont("Consolas", 64, bold=True)
    font_small = pygame.font.SysFont("Consolas", 32)
    font_count = pygame.font.SysFont("Consolas", 48, bold=True)
    
    # Main message
    text1 = font_big.render("WAITING FOR PLAYERS", True, (100, 200, 255))
    text1_alpha = int(255 * pulse)
    text1.set_alpha(text1_alpha)
    
    # Sub-message
    text2 = font_small.render("Waiting for players to join...", True, (180, 200, 220))
    
    screen.blit(text1, (w // 2 - text1.get_width() // 2, h // 2 - 100))
    screen.blit(text2, (w // 2 - text2.get_width() // 2, h // 2 - 20))
    
    # Player count display (e.g., "1/2")
    if player_count is not None:
        count_text = f"{player_count}/{max_players}"
        count_surf = font_count.render(count_text, True, (100, 255, 200))
        screen.blit(count_surf, (w // 2 - count_surf.get_width() // 2, h // 2 + 50))
    
    # Animated dots
    dots = "." * ((int(t * 3) % 4))
    text_dots = font_small.render(dots, True, (100, 200, 255))
    screen.blit(text_dots, (w // 2 - text_dots.get_width() // 2, h // 2 + 140))


def draw_dead_snake_obstacle(surface, body, grid_offset=(0, 0)):
    """Draw a dead snake body as a hazardous obstacle with skull/danger symbols.
    Creates a visually distinct obstacle appearance with pulsing glow.
    """
    if not body:
        return
    
    t = time.time()
    pulse = 0.5 + 0.5 * math.sin(t * 3.0)  # pulsate for creepy effect
    
    for sx, sy in body:
        ox, oy = grid_offset
        cell_x = sx * CELL_SIZE + ox
        cell_y = sy * CELL_SIZE + oy
        center_x = cell_x + CELL_SIZE // 2
        center_y = cell_y + CELL_SIZE // 2
        
        # Draw dark hazard background
        hazard_color = (60, 30, 30)  # dark red-brown
        pygame.draw.rect(surface, hazard_color, (cell_x + 1, cell_y + 1, CELL_SIZE - 2, CELL_SIZE - 2))
        
        # Draw pulsing glow halo around obstacle
        glow_color = (200, 80, 80)  # red glow
        glow_radius = int(CELL_SIZE // 3 * pulse)
        pygame.draw.circle(surface, (glow_color[0], glow_color[1], glow_color[2], int(100 * pulse)), 
                          (center_x, center_y), glow_radius + 2, width=2)
        
        # Draw X pattern (skull-like danger mark)
        cross_color = (255, 100, 100)
        cross_offset = CELL_SIZE // 4
        # diagonal lines for X
        pygame.draw.line(surface, cross_color, 
                        (cell_x + cross_offset, cell_y + cross_offset),
                        (cell_x + CELL_SIZE - cross_offset, cell_y + CELL_SIZE - cross_offset), 3)
        pygame.draw.line(surface, cross_color,
                        (cell_x + CELL_SIZE - cross_offset, cell_y + cross_offset),
                        (cell_x + cross_offset, cell_y + CELL_SIZE - cross_offset), 3)
        
        # Draw border outline to make it pop as obstacle
        border_color = (255, 150, 150)
        pygame.draw.rect(surface, border_color, (cell_x, cell_y, CELL_SIZE, CELL_SIZE), 2)

