import json
from enum import Enum, auto
from math import ceil, cos, pi, sin
from pathlib import Path

import pygame

from bullet import Bullet
from enemy import Enemy
from player import Player
from powerup import PowerUpType, create_powerup_drop
from settings import (
    BACKGROUND,
    FIREPOWER_DURATION,
    FPS,
    HEIGHT,
    INVINCIBILITY_BLINK_INTERVAL,
    INVINCIBILITY_DURATION,
    MAX_PLAYER_LIVES,
    PLAYER_LIVES,
    SCORE_PER_KILL,
    SHOT_COOLDOWN,
    SPAWN_INTERVAL_BASE,
    SPAWN_INTERVAL_MIN,
    SPAWN_INTERVAL_SCORE_FACTOR,
    WHITE,
    WIDTH,
)


class GameState(Enum):
    START = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()


def new_game():
    return Player(), [], [], 0, 0.0


def load_high_score(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return 0

    if not isinstance(data, dict):
        return 0
    high_score = data.get("high_score")
    if type(high_score) is int and high_score >= 0:
        return high_score
    return 0


def save_high_score(path, high_score):
    try:
        path.write_text(
            json.dumps({"high_score": high_score}, indent=2),
            encoding="utf-8",
        )
    except OSError as error:
        print(f"无法保存最高分到 {path}: {error}")


class Explosion:
    duration = 0.32

    def __init__(self, center):
        self.center = center
        self.elapsed = 0.0
        self.particles = []
        for index in range(10):
            angle = 2 * pi * index / 10
            speed = 70 + (index % 3) * 18
            radius = 2 + index % 2
            color = (255, 210, 80) if index % 2 == 0 else (255, 245, 180)
            self.particles.append((cos(angle), sin(angle), speed, radius, color))

    def update(self, delta_time):
        self.elapsed += delta_time
        return self.elapsed < self.duration

    def draw(self, screen):
        progress = min(self.elapsed / self.duration, 1.0)
        fade = 1.0 - progress
        center_color = tuple(round(channel * fade) for channel in (255, 235, 150))
        center_radius = round(7 * fade)
        if center_radius > 0:
            pygame.draw.circle(screen, center_color, self.center, center_radius)

        for direction_x, direction_y, speed, radius, color in self.particles:
            distance = 6 + speed * self.elapsed
            position = (
                round(self.center[0] + direction_x * distance),
                round(self.center[1] + direction_y * distance),
            )
            faded_color = tuple(round(channel * fade) for channel in color)
            faded_radius = max(1, round(radius * fade))
            pygame.draw.circle(screen, faded_color, position, faded_radius)


def main():
    high_score_path = Path(__file__).resolve().parent / "highscore.json"
    high_score = load_high_score(high_score_path)

    pygame.init()
    audio_available = False
    try:
        pygame.mixer.init()
        audio_available = True
    except pygame.error as error:
        print(f"无法初始化音频设备，跳过音效: {error}")

    sounds = {}
    sound_paths = {
        "shoot_sound": ("shoot.wav", 0.25),
        "explosion_sound": ("explosion.wav", 0.4),
        "gameover_sound": ("gameover.wav", 0.4),
        "restart_sound": ("restart.wav", 0.35),
    }
    if audio_available:
        assets_dir = Path(__file__).resolve().parent / "assets"
        for sound_name, (filename, volume) in sound_paths.items():
            sound_path = assets_dir / filename
            try:
                sound = pygame.mixer.Sound(sound_path)
                sound.set_volume(volume)
                sounds[sound_name] = sound
            except (OSError, pygame.error) as error:
                sounds[sound_name] = None
                print(f"无法加载音效 {sound_path}: {error}，已禁用该音效。")
    else:
        sounds = {sound_name: None for sound_name in sound_paths}

    def play_sound(sound_name, volume=None):
        sound = sounds[sound_name]
        if sound is None:
            return
        try:
            channel = sound.play()
            if volume is not None and channel is not None:
                channel.set_volume(volume)
        except pygame.error as error:
            sounds[sound_name] = None
            print(f"无法播放音效 {sound_name}: {error}，已禁用该音效。")

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("我的飞机大战")
    background_path = Path(__file__).resolve().parent / "assets" / "bg.png"
    try:
        bg_image = pygame.transform.smoothscale(
            pygame.image.load(background_path).convert(),
            (WIDTH, HEIGHT),
        )
    except (OSError, pygame.error) as error:
        bg_image = None
        print(f"无法加载游戏背景图片 {background_path}: {error}，回退到纯色背景。")

    background_overlay = pygame.Surface((WIDTH, HEIGHT))
    background_overlay.fill((0, 0, 0))
    background_overlay.set_alpha(80)

    clock = pygame.time.Clock()
    score_font = pygame.font.Font(None, 36)
    message_font = pygame.font.Font(None, 56)
    help_font = pygame.font.Font(None, 30)
    title_font = pygame.font.Font(None, 68)
    pause_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pause_overlay.fill((0, 0, 0, 170))

    player, bullets, enemies, score, spawn_timer = new_game()
    explosions = []
    powerups = []
    shot_cooldown = 0.0
    lives = PLAYER_LIVES
    invincible_timer = 0.0
    firepower_timer = 0.0
    shield_active = False
    game_state = GameState.START
    running = True

    def reset_game():
        nonlocal player, bullets, enemies, score, spawn_timer
        nonlocal explosions, powerups, shot_cooldown, lives, invincible_timer
        nonlocal firepower_timer, shield_active, game_state
        player, bullets, enemies, score, spawn_timer = new_game()
        explosions = []
        powerups = []
        shot_cooldown = 0.0
        lives = PLAYER_LIVES
        invincible_timer = 0.0
        firepower_timer = 0.0
        shield_active = False
        game_state = GameState.PLAYING
        play_sound("restart_sound")

    while running:
        delta_time = min(clock.tick(FPS) / 1000, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif (
                    game_state == GameState.START
                    and event.key
                    in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)
                ):
                    reset_game()
                elif game_state == GameState.PLAYING and event.key == pygame.K_p:
                    game_state = GameState.PAUSED
                elif game_state == GameState.PAUSED and event.key == pygame.K_p:
                    game_state = GameState.PLAYING
                elif game_state == GameState.GAME_OVER and event.key == pygame.K_r:
                    reset_game()

        if not running:
            break

        if game_state == GameState.PLAYING:
            if invincible_timer > 0:
                invincible_timer = max(0.0, invincible_timer - delta_time)
            if firepower_timer > 0:
                firepower_timer = max(0.0, firepower_timer - delta_time)

            keys = pygame.key.get_pressed()
            player.update(keys, delta_time)

            shot_cooldown -= delta_time
            if keys[pygame.K_SPACE] and shot_cooldown <= 0:
                shot_offsets = (
                    (-12, 0, 12) if firepower_timer > 0 else (0,)
                )
                for offset in shot_offsets:
                    bullets.append(
                        Bullet(player.rect.centerx + offset, player.rect.top)
                    )
                shot_cooldown = SHOT_COOLDOWN
                play_sound("shoot_sound")

            spawn_timer += delta_time
            spawn_interval = max(
                SPAWN_INTERVAL_MIN,
                SPAWN_INTERVAL_BASE - score * SPAWN_INTERVAL_SCORE_FACTOR,
            )
            while spawn_timer >= spawn_interval:
                spawn_timer -= spawn_interval
                enemies.append(Enemy())

            bullets = [bullet for bullet in bullets if bullet.update(delta_time)]
            enemies = [enemy for enemy in enemies if enemy.update(delta_time)]
            powerups = [
                powerup
                for powerup in powerups
                if powerup.update(delta_time)
            ]

            for bullet in bullets[:]:
                for enemy in enemies[:]:
                    if bullet.rect.colliderect(enemy.rect):
                        bullets.remove(bullet)
                        enemies.remove(enemy)
                        score += SCORE_PER_KILL
                        if score > high_score:
                            high_score = score
                        explosions.append(Explosion(enemy.rect.center))
                        dropped_powerup = create_powerup_drop(enemy.rect.center)
                        if dropped_powerup is not None:
                            powerups.append(dropped_powerup)
                        play_sound("explosion_sound")
                        break

            for powerup in powerups[:]:
                if player.rect.colliderect(powerup.rect):
                    powerups.remove(powerup)
                    if powerup.kind == PowerUpType.HEAL:
                        lives = min(MAX_PLAYER_LIVES, lives + 1)
                    elif powerup.kind == PowerUpType.FIRE:
                        firepower_timer = FIREPOWER_DURATION
                    elif powerup.kind == PowerUpType.SHIELD:
                        shield_active = True
                    play_sound("restart_sound", 0.12)

            if invincible_timer <= 0:
                collided_enemy = next(
                    (
                        enemy
                        for enemy in enemies
                        if player.rect.colliderect(enemy.rect)
                    ),
                    None,
                )
                if collided_enemy is not None:
                    enemies.remove(collided_enemy)
                    explosions.append(Explosion(collided_enemy.rect.center))
                    play_sound("explosion_sound")
                    if shield_active:
                        shield_active = False
                    else:
                        lives -= 1
                        invincible_timer = INVINCIBILITY_DURATION
                        if lives <= 0:
                            game_state = GameState.GAME_OVER
                            play_sound("gameover_sound")
                            save_high_score(high_score_path, high_score)
                            bullets.clear()
                            enemies.clear()
                            explosions.clear()
                            powerups.clear()
                            firepower_timer = 0.0
                            shield_active = False

        if game_state in (GameState.PLAYING, GameState.GAME_OVER):
            explosions = [
                explosion
                for explosion in explosions
                if explosion.update(delta_time)
            ]

        if bg_image is None:
            screen.fill(BACKGROUND)
        else:
            screen.blit(bg_image, (0, 0))
        screen.blit(background_overlay, (0, 0))
        player_visible = (
            invincible_timer <= 0
            or int(
                (INVINCIBILITY_DURATION - invincible_timer)
                / INVINCIBILITY_BLINK_INTERVAL
            )
            % 2
            == 0
        )
        if player_visible:
            player.draw(screen)
        for bullet in bullets:
            bullet.draw(screen)
        for enemy in enemies:
            enemy.draw(screen)
        for powerup in powerups:
            powerup.draw(screen)
        for explosion in explosions:
            explosion.draw(screen)

        score_surface = score_font.render(f"Score: {score}", True, WHITE)
        high_score_surface = score_font.render(
            f"High Score: {high_score}",
            True,
            WHITE,
        )
        lives_surface = score_font.render(f"Lives: {lives}", True, WHITE)
        screen.blit(score_surface, (10, 10))
        screen.blit(high_score_surface, (10, 42))
        screen.blit(lives_surface, (10, 74))
        weapon_status = (
            f"Weapon: FIRE {ceil(firepower_timer)}s"
            if firepower_timer > 0
            else "Weapon: SINGLE"
        )
        screen.blit(help_font.render(weapon_status, True, WHITE), (10, 108))
        if shield_active:
            screen.blit(help_font.render("SHIELD", True, WHITE), (10, 138))

        if game_state == GameState.START:
            title_surface = title_font.render("Plane War", True, WHITE)
            start_surface = help_font.render(
                "Press SPACE or ENTER to Start",
                True,
                WHITE,
            )
            screen.blit(
                title_surface,
                title_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 35)),
            )
            screen.blit(
                start_surface,
                start_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 25)),
            )
        elif game_state == GameState.PAUSED:
            screen.blit(pause_overlay, (0, 0))
            paused_surface = help_font.render(
                "Paused - Press P to Resume",
                True,
                WHITE,
            )
            screen.blit(
                paused_surface,
                paused_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2)),
            )
        elif game_state == GameState.GAME_OVER:
            game_over_surface = message_font.render("Game Over", True, WHITE)
            restart_surface = help_font.render("Press R to Restart", True, WHITE)
            screen.blit(
                game_over_surface,
                game_over_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)),
            )
            screen.blit(
                restart_surface,
                restart_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)),
            )

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
