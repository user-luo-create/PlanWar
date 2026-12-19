from pathlib import Path

import pygame

from settings import HEIGHT, PLAYER_COLOR, PLAYER_SIZE, PLAYER_SPEED, WIDTH


class Player:
    def __init__(self):
        self.rect = pygame.Rect(
            WIDTH // 2 - PLAYER_SIZE // 2,
            HEIGHT - 80,
            PLAYER_SIZE,
            PLAYER_SIZE,
        )
        self.speed = PLAYER_SPEED
        image_path = Path(__file__).resolve().parent / "assets" / "unit_plane_i.png"
        try:
            self.image = pygame.transform.scale(
                pygame.image.load(image_path).convert_alpha(),
                (self.rect.width, self.rect.height),
            )
        except (OSError, pygame.error) as error:
            self.image = None
            print(f"无法加载玩家图片 {image_path}: {error}，回退到绿色矩形。")

    def update(self, keys, delta_time):
        if keys[pygame.K_LEFT]:
            self.rect.x -= round(self.speed * delta_time)
        if keys[pygame.K_RIGHT]:
            self.rect.x += round(self.speed * delta_time)
        if keys[pygame.K_UP]:
            self.rect.y -= round(self.speed * delta_time)
        if keys[pygame.K_DOWN]:
            self.rect.y += round(self.speed * delta_time)
        self.rect.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))

    def draw(self, surface):
        if self.image is None:
            pygame.draw.rect(surface, PLAYER_COLOR, self.rect)
        else:
            surface.blit(self.image, self.rect)
