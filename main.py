import math
import random
import sys
from array import array
from pathlib import Path

import pygame


SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

LEVEL_WIDTH = 3200
GROUND_Y = 610

PLAYER_SIZE = (34, 44)
PLAYER_BIG_SPRITE_SIZE = 128
PLAYER_SMALL_SPRITE_SIZE = 96
PLAYER_INVINCIBLE_FRAMES = FPS * 2
PLAYER_SHRINK_FRAMES = 36
TURTLE_GLIDE_FALL_SPEED = 3.2
TURTLE_FLAP_FRAMES = 16
MUSHROOM_POUND_SPEED = 22
EARTHQUAKE_FRAMES = 32
PLAYER_SPEED = 5.5
JUMP_SPEED = -18.75
GRAVITY = 0.75
MAX_FALL_SPEED = 18

ENEMY_SIZE = (34, 30)
ENEMY_SPEED = 1.5

SKY_TOP = (86, 164, 224)
SKY_BOTTOM = (184, 229, 242)
GROUND = (70, 190, 92)
DIRT = (130, 88, 50)
PLATFORM = (180, 88, 56)
PLATFORM_DARK = (139, 63, 48)
PLATFORM_LIGHT = (220, 125, 76)
PLAYER = (235, 64, 52)
PLAYER_ACCENT = (255, 230, 70)
ENEMY = (96, 66, 160)
COIN = (255, 214, 69)
GOAL = (50, 180, 150)
TEXT = (30, 38, 48)
SHADOW = (42, 60, 50)
BANNER_BG = (255, 245, 190)
BANNER_EDGE = (255, 108, 81)
SAMPLE_RATE = 22050
BASE_DIR = Path(__file__).resolve().parent
HEROES = [
    {
        "id": "mushroom",
        "name": "Mushroom",
        "frame_dir": BASE_DIR / "assets/sprites/mushroom_hero_frames",
        "jump_frame": "4_jump.png",
    },
    {
        "id": "turtle",
        "name": "Turtle",
        "frame_dir": BASE_DIR / "assets/sprites/winged_turtle_frames",
        "jump_frame": "4_jump_flap.png",
    },
]


def lerp_color(a, b, amount):
    return tuple(round(a[i] + (b[i] - a[i]) * amount) for i in range(3))


class SoundBank:
    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None
        self.sounds = {}
        if not self.enabled:
            return

        self.sounds = {
            "jump": self.make_sequence([(520, 0.055), (760, 0.065)], 0.28),
            "coin": self.make_sequence([(1040, 0.045), (1560, 0.08)], 0.34),
            "enemy": self.make_sequence([(260, 0.07), (180, 0.08), (120, 0.07)], 0.36),
            "death": self.make_sequence([(420, 0.08), (300, 0.09), (190, 0.14)], 0.38),
            "complete": self.make_sequence([(620, 0.08), (780, 0.08), (930, 0.1), (1240, 0.16)], 0.34),
        }

    def play(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def make_sequence(self, notes, volume):
        samples = array("h")
        for frequency, duration in notes:
            samples.extend(self.make_square_note(frequency, duration, volume))
            samples.extend([0] * int(SAMPLE_RATE * 0.018))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def make_square_note(self, frequency, duration, volume):
        sample_count = int(SAMPLE_RATE * duration)
        amplitude = round(32767 * volume)
        half_period = max(1, round(SAMPLE_RATE / frequency / 2))
        samples = array("h")
        for i in range(sample_count):
            envelope = 1 - i / sample_count
            value = amplitude if (i // half_period) % 2 == 0 else -amplitude
            samples.append(round(value * envelope))
        return samples


class PlayerSprites:
    def __init__(self, hero):
        self.frames = {}
        self.big_frames = {}
        self.small_frames = {}
        self.hero = hero
        frame_files = {
            "idle": "1_idle.png",
            "run_1": "2_run_1.png",
            "run_2": "3_run_2.png",
            "jump": hero["jump_frame"],
            "hurt": "5_hurt_fall.png",
            "victory": "6_victory.png",
        }
        frame_dir = hero["frame_dir"]
        self.available = frame_dir.exists()
        if not self.available:
            return

        for name, filename in frame_files.items():
            frame_path = frame_dir / filename
            if not frame_path.exists():
                self.available = False
                self.frames.clear()
                self.big_frames.clear()
                self.small_frames.clear()
                return
            frame = pygame.image.load(str(frame_path)).convert_alpha()
            self.big_frames[name] = pygame.transform.scale(frame, (PLAYER_BIG_SPRITE_SIZE, PLAYER_BIG_SPRITE_SIZE))
            self.small_frames[name] = pygame.transform.scale(frame, (PLAYER_SMALL_SPRITE_SIZE, PLAYER_SMALL_SPRITE_SIZE))
            self.frames[name] = self.big_frames[name]

    def get(self, name, facing, size="big"):
        source = self.small_frames if size == "small" else self.big_frames
        image = source.get(name)
        if image and facing < 0:
            return pygame.transform.flip(image, True, False)
        return image


def make_scenery():
    rng = random.Random(42)
    grass_blades = [(x, rng.randint(2, 9), rng.choice([-1, 0, 1])) for x in range(0, LEVEL_WIDTH, 11)]
    pebbles = [(rng.randrange(0, LEVEL_WIDTH), rng.randrange(GROUND_Y + 34, SCREEN_HEIGHT - 6), rng.randint(1, 3)) for _ in range(260)]
    clouds = []
    for i in range(9):
        clouds.append(
            {
                "x": i * 430 + rng.randint(-80, 90),
                "y": 68 + rng.randint(0, 95),
                "scale": rng.uniform(0.75, 1.25),
                "speed": rng.uniform(0.22, 0.38),
            }
        )
    hills = [
        (80, 540, 210, (108, 186, 145), 0.18),
        (420, 525, 270, (98, 172, 136), 0.18),
        (880, 545, 230, (113, 190, 148), 0.18),
        (1360, 515, 300, (96, 168, 132), 0.18),
        (1980, 540, 250, (108, 186, 145), 0.18),
        (2500, 520, 320, (98, 172, 136), 0.18),
        (3040, 540, 230, (113, 190, 148), 0.18),
        (180, 585, 180, (77, 154, 105), 0.3),
        (720, 570, 225, (73, 144, 102), 0.3),
        (1290, 580, 200, (82, 158, 109), 0.3),
        (1880, 565, 250, (76, 148, 104), 0.3),
        (2460, 578, 220, (82, 158, 109), 0.3),
        (3020, 570, 195, (73, 144, 102), 0.3),
    ]
    return {"grass": grass_blades, "pebbles": pebbles, "clouds": clouds, "hills": hills}


class Player:
    def __init__(self, x, y):
        self.spawn = pygame.Vector2(x, y)
        self.rect = pygame.Rect(x, y, *PLAYER_SIZE)
        self.vel = pygame.Vector2(0, 0)
        self.on_ground = False
        self.coins = 0
        self.lives = 3
        self.health = 2
        self.finished_laps = 0
        self.death_timer = 0
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.pending_full_reset = False
        self.facing = 1
        self.glide_timer = 0
        self.flap_timer = 0
        self.ground_pounding = False
        self.pound_impact = False

    def reset_health(self):
        self.health = 2
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.glide_timer = 0
        self.flap_timer = 0
        self.ground_pounding = False
        self.pound_impact = False

    def reset_position(self, reset_health=True):
        self.rect.topleft = self.spawn
        self.vel.update(0, 0)
        self.on_ground = False
        self.death_timer = 0
        if reset_health:
            self.reset_health()

    def update(self, keys, platforms, sounds):
        previous = self.rect.copy()
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        if self.shrink_timer > 0:
            self.shrink_timer -= 1
        if self.glide_timer > 0:
            self.glide_timer -= 1
        if self.flap_timer > 0:
            self.flap_timer -= 1
        self.pound_impact = False

        if self.death_timer > 0:
            self.death_timer -= 1
            self.vel.y = min(self.vel.y + GRAVITY, MAX_FALL_SPEED)
            self.rect.y += round(self.vel.y)
            return previous

        self.vel.x = 0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vel.x = -PLAYER_SPEED
            self.facing = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vel.x = PLAYER_SPEED
            self.facing = 1
        if (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]) and self.on_ground:
            self.vel.y = JUMP_SPEED
            self.on_ground = False
            sounds.play("jump")

        self.rect.x += round(self.vel.x)
        self.resolve_horizontal(platforms)

        max_fall_speed = TURTLE_GLIDE_FALL_SPEED if self.glide_timer > 0 and self.vel.y > 0 else MAX_FALL_SPEED
        if self.ground_pounding:
            self.vel.y = MUSHROOM_POUND_SPEED
        else:
            self.vel.y = min(self.vel.y + GRAVITY, max_fall_speed)
        self.rect.y += round(self.vel.y)
        self.resolve_vertical(platforms)

        if self.rect.top > SCREEN_HEIGHT + 180 and self.die() == "dead":
            sounds.play("death")

        return previous

    def resolve_horizontal(self, platforms):
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.vel.x > 0:
                    self.rect.right = platform.left
                elif self.vel.x < 0:
                    self.rect.left = platform.right

        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(LEVEL_WIDTH, self.rect.right)

    def resolve_vertical(self, platforms):
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.vel.y > 0:
                    self.rect.bottom = platform.top
                    self.vel.y = 0
                    self.on_ground = True
                    self.glide_timer = 0
                    self.flap_timer = 0
                    if self.ground_pounding:
                        self.ground_pounding = False
                        self.pound_impact = True
                elif self.vel.y < 0:
                    self.rect.top = platform.bottom
                    self.vel.y = 0

    def hurt(self):
        if self.death_timer > 0 or self.invincible_timer > 0:
            return "blocked"
        if self.health > 1:
            self.health -= 1
            self.invincible_timer = PLAYER_INVINCIBLE_FRAMES
            self.shrink_timer = PLAYER_SHRINK_FRAMES
            self.vel.y = min(self.vel.y, -5)
            return "damaged"
        return self.die()

    def try_glide(self, hero, sounds):
        if hero["id"] != "turtle" or self.on_ground or self.death_timer > 0:
            return False
        if self.vel.y < 0:
            self.vel.y *= 0.55
        else:
            self.vel.y = min(self.vel.y, TURTLE_GLIDE_FALL_SPEED * 0.65)
        self.glide_timer = 32
        self.flap_timer = TURTLE_FLAP_FRAMES
        sounds.play("jump")
        return True

    def try_ground_pound(self, hero, sounds):
        if hero["id"] != "mushroom" or self.on_ground or self.death_timer > 0:
            return False
        self.ground_pounding = True
        self.glide_timer = 0
        self.flap_timer = 0
        self.vel.x *= 0.35
        self.vel.y = MUSHROOM_POUND_SPEED
        sounds.play("enemy")
        return True

    def die(self):
        if self.death_timer > 0:
            return "blocked"
        self.lives -= 1
        if self.lives <= 0:
            self.pending_full_reset = True
        self.death_timer = 72
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.vel.update(-2.5, -9)
        return "dead"

    def finish_death(self):
        game_over = self.pending_full_reset
        self.pending_full_reset = False
        self.reset_position()
        return game_over

    def visual_scale(self):
        target_scale = 1 if self.health > 1 else PLAYER_SMALL_SPRITE_SIZE / PLAYER_BIG_SPRITE_SIZE
        if self.shrink_timer <= 0:
            return target_scale
        progress = 1 - self.shrink_timer / PLAYER_SHRINK_FRAMES
        overshoot = math.sin(progress * math.pi) * 0.12
        return 1 + (target_scale - 1) * progress + overshoot

    def current_frame_name(self, ticks, level_complete_timer):
        if level_complete_timer > 0:
            return "victory"
        if self.death_timer > 0:
            return "hurt"
        if self.ground_pounding:
            return "hurt"
        if self.flap_timer > 0:
            return "jump"
        if not self.on_ground:
            return "jump" if self.vel.y < 0 else "hurt"
        if abs(self.vel.x) > 0:
            return ["run_1", "idle", "run_2", "idle"][(ticks // 95) % 4]
        return "idle"

    def draw(self, surface, camera_x, sprites, ticks, level_complete_timer):
        draw_rect = self.rect.move(-camera_x, 0)
        frame_name = self.current_frame_name(ticks, level_complete_timer)
        use_small_frame = self.health <= 1 and self.shrink_timer <= 0
        sprite = sprites.get(frame_name, self.facing, "small" if use_small_frame else "big")
        should_blink = self.invincible_timer > 0 and self.death_timer == 0 and (ticks // 90) % 2 == 0

        if self.death_timer > 0:
            pulse = 1 + math.sin(self.death_timer * 0.35) * 0.18
            wobble = math.sin(self.death_timer * 0.25) * 12
            effect_rect = draw_rect.inflate(round(draw_rect.width * (pulse - 1)), round(draw_rect.height * (pulse - 1)))
            effect_rect.x += round(wobble)
            pygame.draw.circle(surface, (255, 210, 90), effect_rect.center, max(effect_rect.width, effect_rect.height) // 2 + 5, 4)
        else:
            draw_shadow(surface, draw_rect.centerx, draw_rect.bottom, 36, 8)

        if should_blink:
            return

        if sprite:
            if self.flap_timer > 0 and self.death_timer == 0:
                flap_scale = 1 + math.sin((1 - self.flap_timer / TURTLE_FLAP_FRAMES) * math.pi) * 0.12
                sprite = pygame.transform.scale(sprite, (round(sprite.get_width() * flap_scale), round(sprite.get_height() * flap_scale)))
            if self.shrink_timer > 0:
                scaled_size = max(1, round(PLAYER_BIG_SPRITE_SIZE * self.visual_scale()))
                sprite = pygame.transform.scale(sprite, (scaled_size, scaled_size))
            sprite_rect = sprite.get_rect()
            sprite_rect.centerx = draw_rect.centerx
            sprite_rect.bottom = draw_rect.bottom + 10
            if self.death_timer > 0:
                sprite = pygame.transform.rotate(sprite, math.sin(self.death_timer * 0.22) * 18)
                sprite_rect = sprite.get_rect(center=sprite_rect.center)
            surface.blit(sprite, sprite_rect)
            return

        pygame.draw.rect(surface, PLAYER, draw_rect, border_radius=5)
        pygame.draw.rect(surface, (255, 112, 86), (draw_rect.x + 5, draw_rect.y + 5, 10, 28), border_radius=3)
        hat = [
            (draw_rect.centerx, draw_rect.top - 18),
            (draw_rect.left - 3, draw_rect.top + 8),
            (draw_rect.right + 3, draw_rect.top + 8),
        ]
        pygame.draw.polygon(surface, PLAYER_ACCENT, hat)
        pygame.draw.line(surface, (180, 42, 44), (draw_rect.left, draw_rect.bottom - 2), (draw_rect.right, draw_rect.bottom - 2), 2)


class Enemy:
    def __init__(self, x, y, patrol_left, patrol_right):
        self.rect = pygame.Rect(x, y, *ENEMY_SIZE)
        self.start = pygame.Vector2(x, y)
        self.patrol_left = patrol_left
        self.patrol_right = patrol_right
        self.direction = -1
        self.alive = True
        self.defeat_timer = 0
        self.stun_timer = 0

    def reset(self):
        self.rect.topleft = self.start
        self.direction = -1
        self.alive = True
        self.defeat_timer = 0
        self.stun_timer = 0

    def update(self, platforms):
        if not self.alive:
            return
        if self.defeat_timer > 0:
            self.defeat_timer -= 1
            if self.defeat_timer == 0:
                self.alive = False
            return
        if self.stun_timer > 0:
            self.stun_timer -= 1
            return

        self.rect.x += round(ENEMY_SPEED * self.direction)
        if self.rect.left <= self.patrol_left or self.rect.right >= self.patrol_right:
            self.direction *= -1

        self.rect.y += 6
        for platform in platforms:
            if self.rect.colliderect(platform):
                self.rect.bottom = platform.top
                break

    def draw(self, surface, camera_x):
        if not self.alive:
            return
        draw_rect = self.rect.move(-camera_x, 0)
        if self.defeat_timer > 0:
            progress = 1 - self.defeat_timer / 28
            draw_rect = draw_rect.inflate(round(22 * progress), -round(20 * progress))
            draw_rect.bottom = self.rect.bottom
            pygame.draw.circle(surface, (255, 220, 90), (draw_rect.centerx, draw_rect.top - 8), round(6 + progress * 14), 2)
        draw_shadow(surface, draw_rect.centerx, draw_rect.bottom, 34, 7)
        pygame.draw.ellipse(surface, ENEMY, draw_rect)
        pygame.draw.arc(surface, (134, 103, 192), draw_rect.inflate(-6, -7), math.pi, math.tau, 3)
        eye_x = draw_rect.centerx + 7 * self.direction
        pygame.draw.circle(surface, (250, 250, 250), (eye_x, draw_rect.y + 10), 4)
        pygame.draw.circle(surface, TEXT, (eye_x, draw_rect.y + 10), 2)
        if self.stun_timer > 0:
            orbit = (self.stun_timer // 8) % 18
            for i in range(3):
                angle = math.tau * i / 3 + orbit * 0.35
                x = draw_rect.centerx + round(math.cos(angle) * 18)
                y = draw_rect.top - 10 + round(math.sin(angle) * 5)
                pygame.draw.circle(surface, (255, 230, 86), (x, y), 4)

    def defeat(self):
        if self.defeat_timer == 0:
            self.defeat_timer = 28

    def stun(self, frames):
        if self.alive and self.defeat_timer == 0:
            self.stun_timer = max(self.stun_timer, frames)


class Coin:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 22, 22)
        self.base_y = y
        self.collected = False

    def reset(self):
        self.collected = False

    def update(self, ticks):
        bob = math.sin(ticks / 240) * 4
        self.rect.y = round(self.base_y + bob)

    def draw(self, surface, camera_x):
        if self.collected:
            return
        draw_rect = self.rect.move(-camera_x, 0)
        draw_shadow(surface, draw_rect.centerx, draw_rect.bottom + 4, 22, 5)
        pygame.draw.circle(surface, COIN, draw_rect.center, 11)
        pygame.draw.circle(surface, (244, 170, 38), draw_rect.center, 11, 3)
        pygame.draw.circle(surface, (255, 246, 150), (draw_rect.centerx - 4, draw_rect.centery - 4), 4)


class BurstEffect:
    def __init__(self, x, y, color, count=8):
        rng = random.Random(x * 13 + y * 7)
        self.particles = []
        for i in range(count):
            angle = math.tau * i / count + rng.uniform(-0.18, 0.18)
            speed = rng.uniform(2.0, 4.2)
            self.particles.append(
                {
                    "pos": pygame.Vector2(x, y),
                    "vel": pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed - 1.2),
                    "radius": rng.randint(3, 6),
                }
            )
        self.color = color
        self.timer = 34
        self.duration = 34
        self.done = False

    def update(self):
        self.timer -= 1
        for particle in self.particles:
            particle["vel"].y += 0.12
            particle["pos"] += particle["vel"]
        self.done = self.timer <= 0

    def draw(self, surface, camera_x):
        alpha = max(0, self.timer / self.duration)
        for particle in self.particles:
            radius = max(1, round(particle["radius"] * alpha))
            x = round(particle["pos"].x - camera_x)
            y = round(particle["pos"].y)
            pygame.draw.circle(surface, self.color, (x, y), radius)


class Banner:
    def __init__(self, text, timer=120):
        self.text = text
        self.timer = timer
        self.duration = timer
        self.done = False

    def update(self):
        self.timer -= 1
        self.done = self.timer <= 0

    def draw(self, surface, font):
        progress = 1 - self.timer / self.duration
        if progress < 0.18:
            y = round(-70 + (SCREEN_HEIGHT * 0.32 + 70) * (progress / 0.18))
        elif progress > 0.82:
            y = round(SCREEN_HEIGHT * 0.32 - 90 * ((progress - 0.82) / 0.18))
        else:
            y = round(SCREEN_HEIGHT * 0.32 + math.sin(self.timer * 0.18) * 3)

        text_surface = font.render(self.text, True, TEXT)
        rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, y))
        panel = rect.inflate(58, 24)
        pygame.draw.rect(surface, BANNER_BG, panel, border_radius=6)
        pygame.draw.rect(surface, BANNER_EDGE, panel, 4, border_radius=6)
        surface.blit(text_surface, rect)


def make_level():
    platforms = [
        pygame.Rect(0, GROUND_Y, LEVEL_WIDTH, 110),
        pygame.Rect(260, 470, 150, 24),
        pygame.Rect(560, 360, 160, 24),
        pygame.Rect(860, 450, 170, 24),
        pygame.Rect(1200, 320, 180, 24),
        pygame.Rect(1530, 490, 150, 24),
        pygame.Rect(1850, 390, 170, 24),
        pygame.Rect(2180, 280, 190, 24),
        pygame.Rect(2520, 450, 150, 24),
        pygame.Rect(2820, 360, 140, 24),
    ]

    coins = [
        Coin(315, 430),
        Coin(605, 320),
        Coin(665, 320),
        Coin(910, 410),
        Coin(1260, 280),
        Coin(1600, 450),
        Coin(1905, 350),
        Coin(2240, 240),
        Coin(2300, 240),
        Coin(2575, 410),
        Coin(2875, 320),
        Coin(3060, 565),
    ]

    enemies = [
        Enemy(470, 560, 440, 720),
        Enemy(1030, 560, 980, 1240),
        Enemy(1720, 560, 1660, 1960),
        Enemy(2450, 560, 2380, 2680),
    ]

    goal = pygame.Rect(3110, 440, 28, 170)
    return platforms, coins, enemies, goal


def reset_world(player, coins, enemies):
    player.reset_position()
    for coin in coins:
        coin.reset()
    for enemy in enemies:
        enemy.reset()


def handle_enemy_collisions(player, previous_player_rect, enemies, effects, sounds):
    if player.death_timer > 0:
        return
    for enemy in enemies:
        if not enemy.alive or enemy.defeat_timer > 0 or not player.rect.colliderect(enemy.rect):
            continue

        was_above = previous_player_rect.bottom <= enemy.rect.top + 10
        is_falling = player.vel.y > 0
        if was_above and is_falling:
            enemy.defeat()
            effects.append(BurstEffect(enemy.rect.centerx, enemy.rect.top, (255, 220, 90), 7))
            sounds.play("enemy")
            player.vel.y = JUMP_SPEED * 0.55
            player.rect.bottom = enemy.rect.top
        else:
            damage_result = player.hurt()
            if damage_result == "damaged":
                effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (255, 108, 81), 10))
                sounds.play("enemy")
            elif damage_result == "dead":
                effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (255, 108, 81), 10))
                sounds.play("death")


def draw_shadow(surface, center_x, bottom_y, width, height):
    shadow_rect = pygame.Rect(0, 0, width, height)
    shadow_rect.center = (center_x, bottom_y + 3)
    shadow_surface = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surface, (*SHADOW, 60), shadow_surface.get_rect())
    surface.blit(shadow_surface, shadow_rect)


def draw_platform(surface, rect, camera_x, scenery):
    draw_rect = rect.move(-camera_x, 0)
    if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
        return

    if rect.width >= LEVEL_WIDTH:
        pygame.draw.rect(surface, GROUND, draw_rect)
        grass_top = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, 22)
        pygame.draw.rect(surface, (91, 205, 102), grass_top)
        pygame.draw.line(surface, (142, 230, 120), (draw_rect.left, draw_rect.top + 3), (draw_rect.right, draw_rect.top + 3), 3)
        dirt = pygame.Rect(draw_rect.x, draw_rect.y + 22, draw_rect.width, draw_rect.height - 22)
        pygame.draw.rect(surface, DIRT, dirt)
        for y in range(dirt.top + 7, dirt.bottom, 16):
            pygame.draw.line(surface, (112, 70, 43), (dirt.left, y), (dirt.right, y), 1)
        for world_x, blade_height, lean in scenery["grass"]:
            if rect.left <= world_x <= rect.right:
                x = round(world_x - camera_x)
                if -10 <= x <= SCREEN_WIDTH + 10:
                    pygame.draw.line(surface, (44, 147, 72), (x, rect.top + 18), (x + lean, rect.top + 18 - blade_height), 2)
        for world_x, world_y, radius in scenery["pebbles"]:
            if rect.left <= world_x <= rect.right and rect.top <= world_y <= rect.bottom:
                x = round(world_x - camera_x)
                if -5 <= x <= SCREEN_WIDTH + 5:
                    pygame.draw.circle(surface, (103, 66, 45), (x, world_y), radius)
        return

    pygame.draw.rect(surface, PLATFORM, draw_rect, border_radius=2)
    pygame.draw.line(surface, PLATFORM_LIGHT, (draw_rect.left + 2, draw_rect.top + 3), (draw_rect.right - 3, draw_rect.top + 3), 3)
    pygame.draw.line(surface, PLATFORM_DARK, (draw_rect.left, draw_rect.bottom - 3), (draw_rect.right, draw_rect.bottom - 3), 3)
    for x in range(draw_rect.left, draw_rect.right, 32):
        pygame.draw.line(surface, PLATFORM_DARK, (x, draw_rect.top + 4), (x, draw_rect.bottom - 4), 1)
    for x in range(draw_rect.left + 16, draw_rect.right, 32):
        pygame.draw.line(surface, (197, 96, 59), (x, draw_rect.centery), (min(x + 20, draw_rect.right), draw_rect.centery), 1)


def draw_background(surface, camera_x, scenery):
    for y in range(SCREEN_HEIGHT):
        amount = y / SCREEN_HEIGHT
        pygame.draw.line(surface, lerp_color(SKY_TOP, SKY_BOTTOM, amount), (0, y), (SCREEN_WIDTH, y))

    for x, base_y, radius, color, speed in scenery["hills"]:
        draw_x = (x - camera_x * speed) % (LEVEL_WIDTH + 600) - 300
        pygame.draw.circle(surface, color, (round(draw_x), base_y + radius), radius)

    for cloud in scenery["clouds"]:
        x = (cloud["x"] - camera_x * cloud["speed"]) % (LEVEL_WIDTH + 500) - 250
        draw_cloud(surface, round(x), cloud["y"], cloud["scale"])


def draw_cloud(surface, x, y, scale):
    pieces = [(-32, 8, 21), (0, 0, 30), (34, 8, 23), (64, 14, 16)]
    for dx, dy, radius in pieces:
        pygame.draw.circle(surface, (198, 221, 230), (round(x + dx * scale), round(y + dy * scale + 8)), round(radius * scale))
    for dx, dy, radius in pieces:
        pygame.draw.circle(surface, (244, 251, 255), (round(x + dx * scale), round(y + dy * scale)), round(radius * scale))
    pygame.draw.circle(surface, (255, 255, 255), (round(x - 8 * scale), round(y - 8 * scale)), round(10 * scale))


def draw_goal(surface, goal, camera_x):
    draw_rect = goal.move(-camera_x, 0)
    pygame.draw.rect(surface, GOAL, draw_rect, border_radius=3)
    pygame.draw.line(surface, (34, 132, 116), (draw_rect.right - 4, draw_rect.top), (draw_rect.right - 4, draw_rect.bottom), 3)
    flag = [
        (draw_rect.right - 3, draw_rect.top + 22),
        (draw_rect.right + 62, draw_rect.top + 42),
        (draw_rect.right - 3, draw_rect.top + 64),
    ]
    pygame.draw.polygon(surface, (255, 108, 81), flag)
    pygame.draw.line(surface, (255, 179, 118), flag[0], flag[1], 3)
    pygame.draw.circle(surface, (255, 245, 190), (draw_rect.centerx, goal.y + 20), 22)
    pygame.draw.circle(surface, (255, 255, 230), (draw_rect.centerx - 5, goal.y + 15), 8)


def draw_hud(surface, font, player):
    size_label = "Big" if player.health > 1 else "Small"
    label = f"Coins: {player.coins}   Lives: {player.lives}   Size: {size_label}   Laps: {player.finished_laps}"
    text = font.render(label, True, TEXT)
    surface.blit(text, (20, 16))


def draw_character_select(surface, scenery, hero_sprites, selected_index, title_font, font, ticks, message=None):
    draw_background(surface, 0, scenery)
    ground_preview = pygame.Rect(0, GROUND_Y, LEVEL_WIDTH, 70)
    draw_platform(surface, ground_preview, 0, scenery)

    title = title_font.render("CHOOSE YOUR HERO", True, TEXT)
    surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 90)))

    if message:
        message_text = font.render(message, True, BANNER_EDGE)
        surface.blit(message_text, message_text.get_rect(center=(SCREEN_WIDTH // 2, 140)))

    card_w = 250
    card_h = 250
    start_x = SCREEN_WIDTH // 2 - card_w - 48
    card_y = 185
    for index, hero in enumerate(HEROES):
        rect = pygame.Rect(start_x + index * (card_w + 72), card_y, card_w, card_h)
        selected = index == selected_index
        pygame.draw.rect(surface, BANNER_BG if selected else (235, 246, 233), rect, border_radius=8)
        pygame.draw.rect(surface, BANNER_EDGE if selected else (108, 154, 130), rect, 5 if selected else 3, border_radius=8)

        sprite = hero_sprites[index].get("idle", 1)
        if sprite:
            bob = round(math.sin(ticks / 220) * 5)
            preview = pygame.transform.scale(sprite, (128, 128))
            surface.blit(preview, preview.get_rect(center=(rect.centerx, rect.y + 108 + bob)))

        label = font.render(hero["name"], True, TEXT)
        surface.blit(label, label.get_rect(center=(rect.centerx, rect.bottom - 58)))

        key_label = font.render("1" if index == 0 else "2", True, BANNER_EDGE if selected else TEXT)
        key_rect = pygame.Rect(0, 0, 34, 34)
        key_rect.center = (rect.centerx, rect.bottom - 24)
        pygame.draw.rect(surface, (255, 255, 255), key_rect, border_radius=5)
        pygame.draw.rect(surface, (160, 178, 160), key_rect, 2, border_radius=5)
        surface.blit(key_label, key_label.get_rect(center=key_rect.center))

    prompt = font.render("Left/Right or 1/2 to choose    Enter/Space to start", True, TEXT)
    surface.blit(prompt, prompt.get_rect(center=(SCREEN_WIDTH // 2, 500)))


def main():
    try:
        pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 256)
        pygame.init()
        pygame.mixer.init()
    except pygame.error:
        pygame.init()
    pygame.display.set_caption("Shape Scroller")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 34)
    banner_font = pygame.font.Font(None, 58)
    title_font = pygame.font.Font(None, 66)
    sounds = SoundBank()
    hero_sprites = [PlayerSprites(hero) for hero in HEROES]
    selected_hero = 0
    player_sprites = hero_sprites[selected_hero]
    game_state = "select"
    select_message = None

    platforms, coins, enemies, goal = make_level()
    scenery = make_scenery()
    player = Player(70, GROUND_Y - PLAYER_SIZE[1])
    camera_x = 0
    shake_timer = 0
    effects = []
    banners = []
    level_complete_timer = 0

    running = True
    while running:
        ticks = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif game_state == "select":
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        selected_hero = (selected_hero - 1) % len(HEROES)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        selected_hero = (selected_hero + 1) % len(HEROES)
                    elif event.key == pygame.K_1:
                        selected_hero = 0
                    elif event.key == pygame.K_2:
                        selected_hero = min(1, len(HEROES) - 1)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        player_sprites = hero_sprites[selected_hero]
                        player.coins = 0
                        player.lives = 3
                        player.finished_laps = 0
                        reset_world(player, coins, enemies)
                        effects.clear()
                        banners = [Banner("LEVEL START", 110)]
                        level_complete_timer = 0
                        game_state = "play"
                        select_message = None
                elif event.key == pygame.K_r:
                    player.coins = 0
                    player.lives = 3
                    player.finished_laps = 0
                    reset_world(player, coins, enemies)
                    effects.clear()
                    banners = [Banner("LEVEL START", 110)]
                    level_complete_timer = 0
                    shake_timer = 0
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    if player.try_ground_pound(HEROES[selected_hero], sounds):
                        effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (255, 214, 69), 7))
                    elif player.try_glide(HEROES[selected_hero], sounds):
                        effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (238, 248, 255), 5))

        if game_state == "select":
            draw_character_select(screen, scenery, hero_sprites, selected_hero, title_font, font, ticks, select_message)
            pygame.display.flip()
            clock.tick(FPS)
            continue

        keys = pygame.key.get_pressed()
        previous_death_timer = player.death_timer
        if level_complete_timer == 0:
            previous_player_rect = player.update(keys, platforms, sounds)
        else:
            previous_player_rect = player.rect.copy()

        if previous_death_timer > 0 and player.death_timer == 0:
            game_over = player.finish_death()
            previous_player_rect = player.rect.copy()
            if game_over:
                player.coins = 0
                player.lives = 3
                player.finished_laps = 0
                reset_world(player, coins, enemies)
                effects.clear()
                banners.clear()
                level_complete_timer = 0
                shake_timer = 0
                select_message = "GAME OVER"
                game_state = "select"
                continue
            banners.append(Banner("TRY AGAIN", 80))

        for enemy in enemies:
            enemy.update(platforms)
        handle_enemy_collisions(player, previous_player_rect, enemies, effects, sounds)

        for coin in coins:
            coin.update(ticks)
            if not coin.collected and player.rect.colliderect(coin.rect):
                coin.collected = True
                player.coins += 1
                effects.append(BurstEffect(coin.rect.centerx, coin.rect.centery, COIN, 9))
                sounds.play("coin")

        if level_complete_timer == 0 and player.rect.colliderect(goal):
            player.finished_laps += 1
            level_complete_timer = 96
            banners.append(Banner("LEVEL COMPLETE", 96))
            effects.append(BurstEffect(goal.centerx, goal.y + 48, (255, 108, 81), 14))
            sounds.play("complete")

        if level_complete_timer > 0:
            level_complete_timer -= 1
            if level_complete_timer == 0:
                reset_world(player, coins, enemies)
                effects.clear()
                banners.append(Banner("LEVEL START", 100))
                shake_timer = 0

        if player.pound_impact:
            player.pound_impact = False
            shake_timer = EARTHQUAKE_FRAMES
            sounds.play("enemy")
            effects.append(BurstEffect(player.rect.centerx, player.rect.bottom, (255, 214, 69), 14))
            for enemy in enemies:
                enemy.stun(random.randint(FPS * 2, FPS * 4))

        for effect in effects:
            effect.update()
        effects = [effect for effect in effects if not effect.done]

        for banner in banners:
            banner.update()
        banners = [banner for banner in banners if not banner.done]

        target_camera = player.rect.centerx - SCREEN_WIDTH // 2
        camera_x += (target_camera - camera_x) * 0.12
        camera_x = max(0, min(camera_x, LEVEL_WIDTH - SCREEN_WIDTH))
        shake_x = 0
        if shake_timer > 0:
            shake_timer -= 1
            strength = 10 * (shake_timer / EARTHQUAKE_FRAMES)
            shake_x = round(math.sin(shake_timer * 1.9) * strength)

        render_camera_x = camera_x - shake_x
        draw_background(screen, render_camera_x, scenery)
        for platform in platforms:
            draw_platform(screen, platform, render_camera_x, scenery)
        for coin in coins:
            coin.draw(screen, render_camera_x)
        for enemy in enemies:
            enemy.draw(screen, render_camera_x)
        for effect in effects:
            effect.draw(screen, render_camera_x)

        draw_goal(screen, goal, render_camera_x)
        player.draw(screen, render_camera_x, player_sprites, ticks, level_complete_timer)
        draw_hud(screen, font, player)
        for banner in banners:
            banner.draw(screen, banner_font)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
