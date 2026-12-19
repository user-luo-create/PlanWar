import random
from pathlib import Path

import pygame

from settings import (
    ENEMY_COLOR,
    ENEMY_MAX_SPEED,
    ENEMY_MIN_SPEED,
    ENEMY_SIZE,
    HEIGHT,
    WIDTH,
)


class Enemy:
    def __init__(self):
        self.rect = pygame.Rect(
            random.randint(0, WIDTH - ENEMY_SIZE),
            -ENEMY_SIZE,
            ENEMY_SIZE,
            ENEMY_SIZE,
        )
        self.speed = random.randint(ENEMY_MIN_SPEED, ENEMY_MAX_SPEED)
        image_path = Path(__file__).resolve().parent / "assets" / "enemy.png"
        try:
            image = pygame.image.load(image_path).convert_alpha()
            image = pygame.transform.scale(image, self.rect.size)
            self.image = pygame.transform.rotate(image, 180)
        except (OSError, pygame.error) as error:
            self.image = None
            print(f"无法加载敌机图片 {image_path}: {error}，回退到红色矩形。")

    def update(self, delta_time):
        self.rect.y += round(self.speed * delta_time)
        return self.rect.top <= HEIGHT

    def draw(self, surface):
        if self.image is None:
            pygame.draw.rect(surface, ENEMY_COLOR, self.rect)
        else:
            surface.blit(self.image, self.rect)
