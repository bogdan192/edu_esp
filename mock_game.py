import threading
import random
import time
from flask import Flask, jsonify
import pygame

# Game settings
WIDTH, HEIGHT = 600, 400
PLAYER_SIZE = 20
ITEM_SIZE = 10
NUM_ITEMS = 5

# Game state
player_pos = [WIDTH // 2, HEIGHT // 2]
items = [[random.randint(0, WIDTH), random.randint(0, HEIGHT)] for _ in range(NUM_ITEMS)]

app = Flask(__name__)

@app.route('/positions')
def get_positions():
    return jsonify({
        'player': {'x': player_pos[0], 'y': player_pos[1]},
        'items': [{'x': item[0], 'y': item[1]} for item in items]
    })

def run_flask():
    app.run(port=5000, debug=False, use_reloader=False)

def move_items():
    for item in items:
        item[0] += random.randint(-2, 2)
        item[1] += random.randint(-2, 2)
        item[0] = max(0, min(WIDTH, item[0]))
        item[1] = max(0, min(HEIGHT, item[1]))

def main():
    threading.Thread(target=run_flask, daemon=True).start()
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            player_pos[0] -= 5
        if keys[pygame.K_RIGHT]:
            player_pos[0] += 5
        if keys[pygame.K_UP]:
            player_pos[1] -= 5
        if keys[pygame.K_DOWN]:
            player_pos[1] += 5
        player_pos[0] = max(0, min(WIDTH, player_pos[0]))
        player_pos[1] = max(0, min(HEIGHT, player_pos[1]))
        move_items()
        screen.fill((30, 30, 30))
        pygame.draw.rect(screen, (0, 255, 0), (*player_pos, PLAYER_SIZE, PLAYER_SIZE))
        for item in items:
            pygame.draw.rect(screen, (255, 255, 0), (*item, ITEM_SIZE, ITEM_SIZE))
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()

if __name__ == '__main__':
    main()

