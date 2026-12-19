import pygame

from settings import (
    BULLET_COLOR,
    BULLET_CORE_COLOR,
    BULLET_GLOW_COLOR,
    BULLET_HEIGHT,
    BULLET_SPEED,
    BULLET_WIDTH,
)


class Bullet:
    def __init__(self, x, y):
        self.rect = pygame.Rect(
            x - BULLET_WIDTH // 2,
            y - BULLET_HEIGHT,
            BULLET_WIDTH,
            BULLET_HEIGHT,
        )
        self.speed = BULLET_SPEED

    def update(self, delta_time):
        self.rect.y -= round(self.speed * delta_time)
        return self.rect.bottom >= 0

    def draw(self, surface):
        pygame.draw.rect(surface, BULLET_GLOW_COLOR, self.rect.inflate(6, 8))
        pygame.draw.rect(surface, BULLET_COLOR, self.rect)
        core_rect = pygame.Rect(
            self.rect.centerx - 1,
            self.rect.top + 1,
            2,
            self.rect.height - 2,
        )
        pygame.draw.rect(surface, BULLET_CORE_COLOR, core_rect)
