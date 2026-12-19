from enum import Enum, auto
import random

import pygame

from settings import HEIGHT, POWERUP_DROP_CHANCE, POWERUP_FALL_SPEED


class PowerUpType(Enum):
    HEAL = auto()
    FIRE = auto()
    SHIELD = auto()


class PowerUp:
    SIZE = 24

    def __init__(self, center, kind):
        self.kind = kind
        self.rect = pygame.Rect(0, 0, self.SIZE, self.SIZE)
        self.rect.center = center
        self.speed = POWERUP_FALL_SPEED

    def update(self, delta_time):
        self.rect.y += round(self.speed * delta_time)
        return self.rect.top <= HEIGHT

    def draw(self, surface):
        center_x, center_y = self.rect.center
        if self.kind == PowerUpType.HEAL:
            pygame.draw.rect(
                surface,
                (70, 255, 110),
                pygame.Rect(center_x - 3, center_y - 9, 6, 18),
            )
            pygame.draw.rect(
                surface,
                (70, 255, 110),
                pygame.Rect(center_x - 9, center_y - 3, 18, 6),
            )
        elif self.kind == PowerUpType.FIRE:
            pygame.draw.polygon(
                surface,
                (255, 145, 30),
                (
                    (center_x, self.rect.top),
                    (self.rect.right - 1, center_y),
                    (center_x, self.rect.bottom - 1),
                    (self.rect.left, center_y),
                ),
            )
            pygame.draw.polygon(
                surface,
                (255, 235, 80),
                (
                    (center_x, center_y - 6),
                    (center_x + 5, center_y),
                    (center_x, center_y + 6),
                    (center_x - 5, center_y),
                ),
            )
        else:
            pygame.draw.circle(surface, (50, 235, 255), self.rect.center, 10, 3)
            pygame.draw.circle(surface, (170, 255, 255), self.rect.center, 4)


def create_powerup_drop(center):
    if random.random() >= POWERUP_DROP_CHANCE:
        return None
    return PowerUp(center, random.choice(tuple(PowerUpType)))
