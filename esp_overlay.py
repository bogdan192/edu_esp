import requests
import pygame
import time

WIDTH, HEIGHT = 600, 400
PLAYER_SIZE = 20
ITEM_SIZE = 10

API_URL = 'http://localhost:5000/positions'

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption('ESP Overlay')
clock = pygame.time.Clock()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    try:
        resp = requests.get(API_URL, timeout=0.2)
        data = resp.json()
        player = data['player']
        items = data['items']
    except Exception:
        player = {'x': 0, 'y': 0}
        items = []
    screen.fill((0, 0, 0))
    # Draw player
    pygame.draw.rect(screen, (0, 255, 0), (player['x'], player['y'], PLAYER_SIZE, PLAYER_SIZE), 2)
    # Draw items
    for item in items:
        pygame.draw.rect(screen, (255, 0, 0), (item['x'], item['y'], ITEM_SIZE, ITEM_SIZE), 2)
    pygame.display.flip()
    clock.tick(30)
pygame.quit()

