import ctypes
import time
import random
import math
import pygame

# --- FPS Simulation Parameters ---
SCREEN_W, SCREEN_H = 800, 600
PLAYER_FOV = math.radians(60)
PLAYER_SPEED = 5
BULLET_SPEED = 15
ENEMY_SPEED = 2
NUM_ENEMIES = 5
NUM_OBJECTS = 5
NUM_WALLS = 6
PATH_LENGTH = 20

# --- Data Structures ---
class Player(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("angle", ctypes.c_float),
        ("health", ctypes.c_int),
        ("path", ctypes.c_int * (2 * PATH_LENGTH)),
    ]

class Enemy(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("health", ctypes.c_int),
        ("alive", ctypes.c_int),
        ("path", ctypes.c_int * (2 * PATH_LENGTH)),
    ]

class Object(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("type", ctypes.c_int),  # 0=health, 1=ammo
    ]

class Wall(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("w", ctypes.c_int),
        ("h", ctypes.c_int),
    ]

PlayerArr = Player * 1
EnemyArr = Enemy * NUM_ENEMIES
ObjectArr = Object * NUM_OBJECTS
WallArr = Wall * NUM_WALLS

player = PlayerArr()
enemies = EnemyArr()
objects = ObjectArr()
walls = WallArr()

# --- Initialization ---
player[0].x = SCREEN_W // 2
player[0].y = SCREEN_H // 2
player[0].angle = 0.0
player[0].health = 100

for i in range(NUM_ENEMIES):
    enemies[i].x = random.randint(100, SCREEN_W-100)
    enemies[i].y = random.randint(100, SCREEN_H-100)
    enemies[i].health = 100
    enemies[i].alive = 1

for i in range(NUM_OBJECTS):
    objects[i].x = random.randint(50, SCREEN_W-50)
    objects[i].y = random.randint(50, SCREEN_H-50)
    objects[i].type = random.choice([0, 1])

for i in range(NUM_WALLS):
    walls[i].x = random.randint(0, SCREEN_W-100)
    walls[i].y = random.randint(0, SCREEN_H-100)
    walls[i].w = random.randint(60, 120)
    walls[i].h = random.randint(20, 80)

# --- Write addresses for ESP ---
def write_addresses():
    with open("../object_addr.txt", "w") as f:
        f.write(f"player:0x{ctypes.addressof(player):x}\n")
        f.write(f"enemies:0x{ctypes.addressof(enemies):x}\n")
        f.write(f"objects:0x{ctypes.addressof(objects):x}\n")
        f.write(f"walls:0x{ctypes.addressof(walls):x}\n")
write_addresses()

# --- FPS Game Loop ---
pygame.init()
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)
bullets = []
player_path_idx = 0
enemy_path_idx = [0] * NUM_ENEMIES

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            dx = mx - player[0].x
            dy = my - player[0].y
            player[0].angle = math.atan2(dy, dx)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click to shoot
                bx = player[0].x
                by = player[0].y
                angle = player[0].angle
                bullets.append({"x": bx, "y": by, "angle": angle, "life": 40})
    keys = pygame.key.get_pressed()
    if keys[pygame.K_w]:
        player[0].x += int(PLAYER_SPEED * math.cos(player[0].angle))
        player[0].y += int(PLAYER_SPEED * math.sin(player[0].angle))
    if keys[pygame.K_s]:
        player[0].x -= int(PLAYER_SPEED * math.cos(player[0].angle))
        player[0].y -= int(PLAYER_SPEED * math.sin(player[0].angle))
    if keys[pygame.K_a]:
        player[0].x += int(PLAYER_SPEED * math.cos(player[0].angle + math.pi/2))
        player[0].y += int(PLAYER_SPEED * math.sin(player[0].angle + math.pi/2))
    if keys[pygame.K_d]:
        player[0].x += int(PLAYER_SPEED * math.cos(player[0].angle - math.pi/2))
        player[0].y += int(PLAYER_SPEED * math.sin(player[0].angle - math.pi/2))
    player[0].x = max(0, min(SCREEN_W, player[0].x))
    player[0].y = max(0, min(SCREEN_H, player[0].y))
    # Update player path
    player[0].path[2 * player_path_idx] = player[0].x
    player[0].path[2 * player_path_idx + 1] = player[0].y
    player_path_idx = (player_path_idx + 1) % PATH_LENGTH
    # Enemy AI: simple patrol or chase
    for i, e in enumerate(enemies):
        if e.alive:
            dx = player[0].x - e.x
            dy = player[0].y - e.y
            dist = math.hypot(dx, dy)
            if dist > 150:
                e.x += int(ENEMY_SPEED * math.copysign(1, dx))
                e.y += int(ENEMY_SPEED * math.copysign(1, dy))
            else:
                e.x += random.randint(-2, 2)
                e.y += random.randint(-2, 2)
            e.x = max(0, min(SCREEN_W, e.x))
            e.y = max(0, min(SCREEN_H, e.y))
            # Update enemy path
            pi = enemy_path_idx[i]
            e.path[2 * pi] = e.x
            e.path[2 * pi + 1] = e.y
            enemy_path_idx[i] = (pi + 1) % PATH_LENGTH
    # Bullet update and collision
    for b in bullets:
        b["x"] += int(BULLET_SPEED * math.cos(b["angle"]))
        b["y"] += int(BULLET_SPEED * math.sin(b["angle"]))
        b["life"] -= 1
        for e in enemies:
            if e.alive and math.hypot(b["x"] - e.x, b["y"] - e.y) < 20:
                e.health -= 50
                if e.health <= 0:
                    e.alive = 0
                b["life"] = 0
    bullets = [b for b in bullets if b["life"] > 0]
    # --- Rendering ---
    screen.fill((30, 30, 30))
    # Draw walls
    for w in walls:
        pygame.draw.rect(screen, (80,80,80), (w.x, w.y, w.w, w.h))
    # Draw objects
    for o in objects:
        color = (0,255,255) if o.type == 0 else (255,255,255)
        pygame.draw.circle(screen, color, (o.x, o.y), 10)
    # Draw enemies
    for e in enemies:
        if e.alive:
            pygame.draw.circle(screen, (255,0,0), (e.x, e.y), 18)
            pygame.draw.arc(screen, (255,255,255), (e.x-20, e.y-20, 40, 40), 0, 2*math.pi, 2)
            health_surf = font.render(f"HP:{e.health}", True, (255,255,255))
            screen.blit(health_surf, (e.x-20, e.y-35))
    # Draw player
    px, py, pa = player[0].x, player[0].y, player[0].angle
    pygame.draw.polygon(screen, (0,255,0), [
        (px + 20*math.cos(pa), py + 20*math.sin(pa)),
        (px + 12*math.cos(pa + math.radians(120)), py + 12*math.sin(pa + math.radians(120))),
        (px + 12*math.cos(pa - math.radians(120)), py + 12*math.sin(pa - math.radians(120)))
    ])
    pygame.draw.arc(screen, (0,200,255), (px-60, py-60, 120, 120), pa-PLAYER_FOV/2, pa+PLAYER_FOV/2, 3)
    health_surf = font.render(f"HP:{player[0].health}", True, (0,255,0))
    screen.blit(health_surf, (px-30, py-40))
    # Draw bullets
    for b in bullets:
        pygame.draw.circle(screen, (255,255,0), (b["x"], b["y"]), 5)
    pygame.display.flip()
    clock.tick(60)
pygame.quit()
