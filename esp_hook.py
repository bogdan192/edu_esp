import win32process
import win32api
import win32gui
import win32con
import struct
import pygame
import psutil
import math

PROCESS_ALL_ACCESS = 0x1F0FFF
PLAYER_SIZE = 20
ITEM_SIZE = 10
TERRAIN_COLOR = (128, 128, 128)

NUM_PLAYER = 1
NUM_ENEMIES = 5
NUM_OBJECTS = 5
NUM_WALLS = 6
PATH_LENGTH = 20
PLAYER_SIZE_BYTES = 4 + 4 + 4 + 4 + (2 * PATH_LENGTH * 4)  # x, y, angle, health, path
ENEMY_SIZE_BYTES = 4 + 4 + 4 + 4 + (2 * PATH_LENGTH * 4)   # x, y, health, alive, path
OBJECT_SIZE_BYTES = 4 + 4 + 4                              # x, y, type
WALL_SIZE_BYTES = 4 + 4 + 4 + 4                            # x, y, w, h

# Detect monitor resolution
pygame.init()
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h

# Read addresses from file
def read_addresses():
    with open("../object_addr.txt", "r") as f:
        lines = f.readlines()
    addr_dict = {}
    for line in lines:
        k, v = line.strip().split(":")
        addr_dict[k] = int(v, 16)
    return addr_dict

addresses = read_addresses()
player_addr = addresses["player"]
enemies_addr = addresses["enemies"]
objects_addr = addresses["objects"]
walls_addr = addresses["walls"]

# Find process by name
def get_pid_by_name(name):
    for proc in psutil.process_iter(['pid', 'name']):
        if proc.info['name'] and name in proc.info['name']:
            return proc.info['pid']
    return None

pid = get_pid_by_name('python.exe')
if not pid:
    print("test_exe.py process not found.")
    exit(1)

process_handle = win32api.OpenProcess(PROCESS_ALL_ACCESS, False, pid)

# Create transparent overlay window
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.NOFRAME)
pygame.display.set_caption('ESP Hook Overlay')
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)
menu_font = pygame.font.SysFont(None, 28)

show_trajectories = True
show_item_values = True
menu_items = [
    ('F1: Show Trajectories', lambda: setattr(globals(), 'show_trajectories', not show_trajectories)),
    ('F2: Show Item Values', lambda: setattr(globals(), 'show_item_values', not show_item_values)),
]

# Make window transparent and click-through
hwnd = pygame.display.get_wm_info()['window']
win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
    win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT)
win32gui.SetLayeredWindowAttributes(hwnd, win32api.RGB(0,0,0), 0, win32con.LWA_COLORKEY)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F1:
                show_trajectories = not show_trajectories
            elif event.key == pygame.K_F2:
                show_item_values = not show_item_values
    try:
        # Read player
        raw_player = win32process.ReadProcessMemory(process_handle, player_addr, NUM_PLAYER * PLAYER_SIZE_BYTES)
        player = []
        for i in range(NUM_PLAYER):
            offset = i * PLAYER_SIZE_BYTES
            x = struct.unpack('i', raw_player[offset:offset+4])[0]
            y = struct.unpack('i', raw_player[offset+4:offset+8])[0]
            angle = struct.unpack('f', raw_player[offset+8:offset+12])[0]
            health = struct.unpack('i', raw_player[offset+12:offset+16])[0]
            path = struct.unpack(f'{2*PATH_LENGTH}i', raw_player[offset+16:offset+16+2*PATH_LENGTH*4])
            player.append({
                'x': x,
                'y': y,
                'angle': angle,
                'health': health,
                'path': [(path[j], path[j+1]) for j in range(0, len(path), 2)]
            })
        # Read enemies
        raw_enemies = win32process.ReadProcessMemory(process_handle, enemies_addr, NUM_ENEMIES * ENEMY_SIZE_BYTES)
        enemies = []
        for i in range(NUM_ENEMIES):
            offset = i * ENEMY_SIZE_BYTES
            x = struct.unpack('i', raw_enemies[offset:offset+4])[0]
            y = struct.unpack('i', raw_enemies[offset+4:offset+8])[0]
            health = struct.unpack('i', raw_enemies[offset+8:offset+12])[0]
            alive = struct.unpack('i', raw_enemies[offset+12:offset+16])[0]
            path = struct.unpack(f'{2*PATH_LENGTH}i', raw_enemies[offset+16:offset+16+2*PATH_LENGTH*4])
            enemies.append({
                'x': x,
                'y': y,
                'health': health,
                'alive': alive,
                'path': [(path[j], path[j+1]) for j in range(0, len(path), 2)]
            })
        # Read objects
        raw_objects = win32process.ReadProcessMemory(process_handle, objects_addr, NUM_OBJECTS * OBJECT_SIZE_BYTES)
        objects = []
        for i in range(NUM_OBJECTS):
            offset = i * OBJECT_SIZE_BYTES
            x = struct.unpack('i', raw_objects[offset:offset+4])[0]
            y = struct.unpack('i', raw_objects[offset+4:offset+8])[0]
            type_ = struct.unpack('i', raw_objects[offset+8:offset+12])[0]
            objects.append({
                'x': x,
                'y': y,
                'type': type_
            })
        # Read walls
        raw_walls = win32process.ReadProcessMemory(process_handle, walls_addr, NUM_WALLS * WALL_SIZE_BYTES)
        walls = []
        for i in range(NUM_WALLS):
            offset = i * WALL_SIZE_BYTES
            x = struct.unpack('i', raw_walls[offset:offset+4])[0]
            y = struct.unpack('i', raw_walls[offset+4:offset+8])[0]
            w = struct.unpack('i', raw_walls[offset+8:offset+12])[0]
            h = struct.unpack('i', raw_walls[offset+12:offset+16])[0]
            walls.append({
                'x': x,
                'y': y,
                'w': w,
                'h': h
            })
    except Exception as e:
        print(f"Memory read error: {e}")
        player, enemies, objects, walls = [], [], [], []
    screen.fill((0, 0, 0))  # Black is transparent
    # Draw menu overlay
    menu_bg = pygame.Surface((320, 70))
    menu_bg.set_alpha(180)
    menu_bg.fill((30, 30, 30))
    screen.blit(menu_bg, (10, 10))
    menu_text1 = menu_font.render(f"F1: Show Trajectories [{'ON' if show_trajectories else 'OFF'}]", True, (255,255,0))
    menu_text2 = menu_font.render(f"F2: Show Item Values [{'ON' if show_item_values else 'OFF'}]", True, (255,255,0))
    screen.blit(menu_text1, (20, 20))
    screen.blit(menu_text2, (20, 50))
    # Draw walls
    for w in walls:
        pygame.draw.rect(screen, TERRAIN_COLOR, (w['x'], w['y'], w['w'], w['h']))
    # Draw player
    for p in player:
        pygame.draw.rect(screen, (0,255,0), (p['x'], p['y'], PLAYER_SIZE, PLAYER_SIZE))
        if show_trajectories and len(p['path']) > 1:
            pygame.draw.lines(screen, (0, 200, 255), False, p['path'], 2)
    # Draw enemies
    for e in enemies:
        if e['alive']:
            pygame.draw.rect(screen, (255,0,0), (e['x'], e['y'], PLAYER_SIZE, PLAYER_SIZE))
            if show_trajectories and len(e['path']) > 1:
                pygame.draw.lines(screen, (255, 100, 100), False, e['path'], 2)
    # Draw objects
    for obj in objects:
        pygame.draw.rect(screen, (0,0,255), (obj['x'], obj['y'], ITEM_SIZE, ITEM_SIZE))
        if show_item_values:
            value_text = 'Health' if obj['type'] == 0 else 'Ammo'
            value_surf = font.render(value_text, True, (255,255,255))
            screen.blit(value_surf, (obj['x'], obj['y']-20))
    pygame.display.flip()
    clock.tick(30)
pygame.quit()
