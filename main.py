import math
import random
import sys
from array import array
from pathlib import Path

import pygame


SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

LEVEL_WIDTH = 7600
GROUND_Y = 610
TRANSITION_FRAMES = 72
REFINERY_SINK_FRAMES = 210
LEVEL_COMPLETE_WAIT_FRAMES = FPS
LEVEL_COMPLETE_EXIT_FRAMES = 190
LEVEL_COMPLETE_TOTAL_FRAMES = REFINERY_SINK_FRAMES + LEVEL_COMPLETE_WAIT_FRAMES + LEVEL_COMPLETE_EXIT_FRAMES
RAIN_BONUS_SPORES = 5
UNDERGROUND_WIDTH = SCREEN_WIDTH
UNDERGROUND_ROOM = pygame.Rect(70, 92, 1140, 518)
UNDERGROUND_LAYER_Y = SCREEN_HEIGHT

PLAYER_SIZE = (34, 44)
PLAYER_BIG_SPRITE_SIZE = 128
PLAYER_SMALL_SPRITE_SIZE = 96
PLAYER_INVINCIBLE_FRAMES = FPS * 2
PLAYER_SHRINK_FRAMES = 36
DOUBLE_JUMP_POSE_FRAMES = 16
MUSHROOM_POUND_SPEED = 22
EARTHQUAKE_FRAMES = 32
DOUBLE_JUMP_SPEED = -16.5
RAIN_CLOUD_FRAMES = 180
RAIN_CLOUD_RISE_FRAMES = 44
RAIN_CLOUD_WIDTH = 224
RAIN_AREA_WIDTH = 168
FIREBALL_SPEED = 9.0
FIREBALL_SIZE = 18
ABILITY_COOLDOWN_FRAMES = FPS * 5
ABILITY_DRAIN_FRAMES = 12
PLAYER_SPEED = 5.0
JUMP_SPEED = -18.75
GRAVITY = 0.75
MAX_FALL_SPEED = 18
PLATFORM_ART_HEIGHT = 36
BACKGROUND_TREE_HILL_SINK = 10
BACKGROUND_HILL_GROUND_BLEED = 96

ENEMY_SIZE = (34, 30)
ENEMY_SPEED = 0.75
ENEMY_SPRITE_SIZE = 72
ENEMY_WALK_FRAME_MS = 150
ENEMY_WALK_SEQUENCE = (0, 1, 0, 2)
MINING_PIPE_SIZE = (95, 78)
DEAD_MUSHROOM_SIZE = (58, 34)
BABY_MUSHROOM_SIZE = (54, 48)
BABY_MUSHROOM_GROUND_OFFSET = 5
BABY_MUSHROOM_GROWTH_FRAMES = 48
BABY_MUSHROOM_RAIN_GROWTH_BONUS = 0.5
SPORE_SIZE = 22
ELEMENTS = [
    ("fire", (226, 64, 48)),
    ("earth", (66, 176, 84)),
    ("water", (58, 130, 232)),
    ("air", (175, 232, 246)),
]
ELEMENT_STONE_SIZE = 34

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
ENEMY_SPRITE_DIR = BASE_DIR / "assets/sprites/extractor_worker"
RESTORATION_SPRITE_DIR = BASE_DIR / "assets/sprites/restoration"
ENVIRONMENT_SPRITE_DIR = BASE_DIR / "assets/sprites/environment"
NATURE_SPRITE_DIR = BASE_DIR / "assets/sprites/nature"
HUD_SPRITE_DIR = BASE_DIR / "assets/sprites/hud"
HEROES = [
    {
        "id": "mushroom",
        "name": "Mushroom",
        "frame_dir": BASE_DIR / "assets/sprites/mushroom_hero_modern_frames",
        "jump_frame": "4_jump.png",
    },
    {
        "id": "turtle",
        "name": "Turtle",
        "frame_dir": BASE_DIR / "assets/sprites/winged_turtle_modern_frames",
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
            "spore": self.make_sequence([(1040, 0.045), (1560, 0.08)], 0.34),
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


def load_enemy_sprites():
    frames = []
    for filename in ("1_walk.png", "2_walk.png", "3_walk.png"):
        frame_path = ENEMY_SPRITE_DIR / filename
        if not frame_path.exists():
            return []
        image = pygame.image.load(str(frame_path)).convert_alpha()
        frames.append(pygame.transform.smoothscale(image, (ENEMY_SPRITE_SIZE, ENEMY_SPRITE_SIZE)))
    return frames


def trim_alpha(image):
    bounds = image.get_bounding_rect()
    if bounds.width == 0 or bounds.height == 0:
        return image
    return image.subsurface(bounds).copy()


def load_restoration_sprites():
    sprite_specs = {
        "dead": "dead_mushroom.png",
        "baby": "baby_mushroom.png",
        "spore": "spore_cluster.png",
    }
    sprites = {}
    for name, filename in sprite_specs.items():
        sprite_path = RESTORATION_SPRITE_DIR / filename
        if not sprite_path.exists():
            continue
        image = pygame.image.load(str(sprite_path)).convert_alpha()
        sprites[name] = trim_alpha(image)
    return sprites


def load_environment_sprites():
    sprite_specs = {
        "refinery": "oil_refinery_goal.png",
        "grass": "grass_tile.png",
        "dirt": "dirt_tile.png",
    }
    sprites = {"clouds": [], "hills": []}
    for name, filename in sprite_specs.items():
        sprite_path = ENVIRONMENT_SPRITE_DIR / filename
        if sprite_path.exists():
            image = pygame.image.load(str(sprite_path)).convert_alpha()
            sprites[name] = trim_alpha(image) if name == "refinery" else image
    cloud_dir = ENVIRONMENT_SPRITE_DIR / "clouds"
    for index in range(1, 7):
        sprite_path = cloud_dir / f"cloud_{index:02}.png"
        if sprite_path.exists():
            sprites["clouds"].append(trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha()))
    hill_dir = ENVIRONMENT_SPRITE_DIR / "hills"
    for index in range(1, 7):
        sprite_path = hill_dir / f"hill_{index:02}.png"
        if sprite_path.exists():
            sprites["hills"].append(trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha()))
    return sprites


def load_nature_sprites():
    sprites = {"grass": [], "bushes": [], "trees": [], "tree_of_life": None}
    groups = {
        "grass": "grass_tuft_",
        "bushes": "bush_",
        "trees": "tree_bg_",
    }
    for group, prefix in groups.items():
        for index in range(1, 6):
            sprite_path = NATURE_SPRITE_DIR / f"{prefix}{index:02}.png"
            if sprite_path.exists():
                sprites[group].append(trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha()))
    tree_path = NATURE_SPRITE_DIR / "tree_of_life.png"
    if tree_path.exists():
        sprites["tree_of_life"] = trim_alpha(pygame.image.load(str(tree_path)).convert_alpha())
    return sprites


def load_hud_sprites():
    sprite_specs = {
        "disabled": "orb_disabled.png",
        "bronze": "orb_bronze.png",
        "silver": "orb_silver.png",
        "gold": "orb_gold.png",
    }
    sprites = {}
    for name, filename in sprite_specs.items():
        sprite_path = HUD_SPRITE_DIR / filename
        if sprite_path.exists():
            sprites[name] = trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha())
    return sprites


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
                "drift_speed": rng.uniform(6.0, 16.0),
                "index": rng.randrange(6),
                "alpha": rng.randint(175, 225),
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
    ground_tufts = []
    for x in range(0, LEVEL_WIDTH + 120, 74):
        ground_tufts.append(
            {
                "x": x,
                "bottom": GROUND_Y + 5,
                "index": 4,
                "scale": 0.72,
            }
        )

    foreground_nature = []
    bush_ranges = []
    occupied_ranges = [(700, 930), (1590, 1795), (2780, 2990), (4135, 4370), (5395, 5620), (6900, 7350)]
    for x in range(190, LEVEL_WIDTH - 380, 155):
        if any(left <= x <= right for left, right in occupied_ranges):
            continue
        if rng.random() < 0.34:
            bush_x = x + rng.randint(-42, 42)
            bush_index = rng.randrange(4)
            bush_scale = rng.uniform(0.82, 1.0)
            bush_widths = (145, 194, 169, 171)
            half_width = round(bush_widths[bush_index] * bush_scale / 2)
            bush_range = (bush_x - half_width - 12, bush_x + half_width + 12)
            if any(bush_range[0] < right and bush_range[1] > left for left, right in bush_ranges):
                continue
            bush_ranges.append(bush_range)
            foreground_nature.append(
                {
                    "x": bush_x,
                    "bottom": GROUND_Y + rng.randint(0, 3),
                    "group": "bushes",
                    "index": bush_index,
                    "scale": bush_scale,
                }
            )
            if foreground_nature[-1]["group"] == "bushes":
                foreground_nature[-1]["bottom"] += 8

    background_trees = []
    for index, (x, base_y, radius, _color, speed) in enumerate(hills):
        if index % 3 == 2:
            continue
        tree_count = 1 if radius < 240 else 2
        for _ in range(tree_count):
            offset = rng.randint(-round(radius * 0.58), round(radius * 0.58))
            background_trees.append(
                {
                    "hill_index": index,
                    "offset": offset,
                    "speed": speed,
                    "index": rng.randrange(5),
                    "scale": rng.uniform(0.42, 1.02) * (0.86 if speed > 0.2 else 1),
                }
            )

    return {
        "grass": grass_blades,
        "pebbles": pebbles,
        "clouds": clouds,
        "hills": hills,
        "ground_tufts": ground_tufts,
        "foreground_nature": foreground_nature,
        "background_trees": background_trees,
    }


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
        self.double_jump_available = True
        self.ground_pounding = False
        self.pound_impact = False

    def reset_health(self):
        self.health = 2
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.glide_timer = 0
        self.flap_timer = 0
        self.double_jump_available = True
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
        if (keys[pygame.K_SPACE] or keys[pygame.K_w]) and self.on_ground:
            self.vel.y = JUMP_SPEED
            self.on_ground = False
            self.double_jump_available = True
            sounds.play("jump")

        self.rect.x += round(self.vel.x)
        self.resolve_horizontal(platforms)

        if self.ground_pounding:
            self.vel.y = MUSHROOM_POUND_SPEED
        else:
            self.vel.y = min(self.vel.y + GRAVITY, MAX_FALL_SPEED)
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
                    self.double_jump_available = True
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

    def try_double_jump(self, sounds):
        if self.on_ground or self.death_timer > 0 or not self.double_jump_available:
            return False
        self.vel.y = DOUBLE_JUMP_SPEED
        self.double_jump_available = False
        self.flap_timer = DOUBLE_JUMP_POSE_FRAMES
        sounds.play("jump")
        return True

    def try_ground_pound(self, sounds):
        if self.on_ground or self.death_timer > 0:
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
            if not self.on_ground:
                return "jump" if self.vel.y < 0 else "hurt"
            if abs(self.vel.x) > 0:
                return ["run_1", "idle", "run_2", "idle"][(ticks // 150) % 4]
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
            return ["run_1", "idle", "run_2", "idle"][(ticks // 150) % 4]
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
                flap_scale = 1 + math.sin((1 - self.flap_timer / DOUBLE_JUMP_POSE_FRAMES) * math.pi) * 0.12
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
    def __init__(self, x, y, direction=-1):
        self.rect = pygame.Rect(x, y, *ENEMY_SIZE)
        self.start = pygame.Vector2(x, y)
        self.start_direction = direction
        self.direction = direction
        self.alive = True
        self.defeat_timer = 0
        self.stun_timer = 0
        self.blast_timer = 0
        self.blast_duration = 86
        self.blast_vel = pygame.Vector2(0, 0)
        self.blast_spin = 1

    def reset(self):
        self.rect.topleft = self.start
        self.direction = self.start_direction
        self.alive = True
        self.defeat_timer = 0
        self.stun_timer = 0
        self.blast_timer = 0
        self.blast_vel.update(0, 0)
        self.blast_spin = 1

    def update(self, platforms, mining_pipes, left_bound=0, right_bound=LEVEL_WIDTH):
        if not self.alive:
            return
        if self.blast_timer > 0:
            self.blast_timer -= 1
            self.blast_vel.y += 0.45
            self.rect.x += round(self.blast_vel.x)
            self.rect.y += round(self.blast_vel.y)
            if self.blast_timer == 0 or self.rect.top > SCREEN_HEIGHT + 120 or self.rect.right < -160 or self.rect.left > LEVEL_WIDTH + 160:
                self.alive = False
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
        if self.rect.left <= left_bound:
            self.rect.left = left_bound
            self.direction = 1
        elif self.rect.right >= right_bound:
            self.rect.right = right_bound
            self.direction = -1

        for pipe in mining_pipes:
            if not self.rect.colliderect(pipe.rect):
                continue
            if self.direction > 0:
                self.rect.right = pipe.rect.left
                self.direction = -1
            else:
                self.rect.left = pipe.rect.right
                self.direction = 1
            break

        self.rect.y += 6
        for platform in platforms:
            if self.rect.colliderect(platform):
                self.rect.bottom = platform.top
                break

    def draw(self, surface, camera_x, sprites=None, ticks=0):
        if not self.alive:
            return
        draw_rect = self.rect.move(-camera_x, 0)
        if self.blast_timer > 0:
            draw_shadow(surface, draw_rect.centerx, draw_rect.bottom, 26, 5)
            if sprites:
                enemy_sprite = sprites[0]
                if self.direction > 0:
                    enemy_sprite = pygame.transform.flip(enemy_sprite, True, False)
                angle = self.blast_spin * (self.blast_duration - self.blast_timer) * 22
                enemy_sprite = pygame.transform.rotate(enemy_sprite, angle)
                sprite_rect = enemy_sprite.get_rect(center=(draw_rect.centerx, draw_rect.centery))
                surface.blit(enemy_sprite, sprite_rect)
                return
            pygame.draw.ellipse(surface, ENEMY, draw_rect)
            spoke_angle = self.blast_spin * (self.blast_duration - self.blast_timer) * 0.38
            pygame.draw.line(
                surface,
                (255, 245, 190),
                draw_rect.center,
                (
                    draw_rect.centerx + round(math.cos(spoke_angle) * 18),
                    draw_rect.centery + round(math.sin(spoke_angle) * 18),
                ),
                3,
            )
            return
        if self.defeat_timer > 0:
            progress = 1 - self.defeat_timer / 28
            draw_rect = draw_rect.inflate(round(22 * progress), -round(20 * progress))
            draw_rect.bottom = self.rect.bottom
            pygame.draw.circle(surface, (255, 220, 90), (draw_rect.centerx, draw_rect.top - 8), round(6 + progress * 14), 2)
        draw_shadow(surface, draw_rect.centerx, draw_rect.bottom, 34, 7)

        if sprites:
            if self.stun_timer > 0 or self.defeat_timer > 0:
                frame_index = 0
            else:
                sequence_index = (ticks // ENEMY_WALK_FRAME_MS) % len(ENEMY_WALK_SEQUENCE)
                frame_index = ENEMY_WALK_SEQUENCE[sequence_index]
            enemy_sprite = sprites[frame_index]
            if self.direction > 0:
                enemy_sprite = pygame.transform.flip(enemy_sprite, True, False)
            if self.defeat_timer > 0:
                squash = max(0.55, self.defeat_timer / 28)
                enemy_sprite = pygame.transform.smoothscale(
                    enemy_sprite,
                    (round(ENEMY_SPRITE_SIZE * (1.1 - squash * 0.1)), round(ENEMY_SPRITE_SIZE * squash)),
                )
            sprite_rect = enemy_sprite.get_rect()
            sprite_rect.centerx = draw_rect.centerx
            sprite_rect.bottom = draw_rect.bottom + 8
            surface.blit(enemy_sprite, sprite_rect)
            if self.stun_timer > 0:
                orbit = (self.stun_timer // 8) % 18
                for i in range(3):
                    angle = math.tau * i / 3 + orbit * 0.35
                    x = sprite_rect.centerx + round(math.cos(angle) * 20)
                    y = sprite_rect.top - 12 + round(math.sin(angle) * 5)
                    pygame.draw.circle(surface, (255, 230, 86), (x, y), 4)
            return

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
            self.stun_timer = 0

    def blast_away(self, direction):
        if self.alive and self.defeat_timer == 0 and self.blast_timer == 0:
            direction = 1 if direction >= 0 else -1
            self.direction = direction
            self.blast_timer = self.blast_duration
            self.blast_vel.update(5.6 * direction, -13.2)
            self.blast_spin = -direction
            self.stun_timer = 0

    def stun(self, frames):
        if self.alive and self.defeat_timer == 0 and self.blast_timer == 0:
            self.stun_timer = max(self.stun_timer, frames)


class MiningPipe:
    def __init__(self, x, bottom):
        self.rect = pygame.Rect(x, bottom - MINING_PIPE_SIZE[1], *MINING_PIPE_SIZE)

    def draw(self, surface, camera_x):
        draw_rect = self.rect.move(-camera_x, 0)
        if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
            return

        draw_shadow(surface, draw_rect.centerx, draw_rect.bottom, draw_rect.width + 18, 8)
        pipe_color = (43, 52, 57)
        pipe_mid = (62, 72, 76)
        pipe_dark = (18, 23, 26)
        pipe_light = (108, 118, 112)
        rust = (149, 75, 38)

        body = pygame.Rect(draw_rect.x + 7, draw_rect.y + 13, draw_rect.width - 14, draw_rect.height - 13)
        pygame.draw.rect(surface, pipe_dark, body, border_radius=6)
        pygame.draw.rect(surface, pipe_color, body.inflate(-6, -6), border_radius=4)

        top_lip = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, 18)
        pygame.draw.rect(surface, pipe_mid, top_lip, border_radius=6)
        pygame.draw.rect(surface, pipe_dark, top_lip, 3, border_radius=6)
        pygame.draw.line(surface, pipe_light, (top_lip.left + 7, top_lip.top + 4), (top_lip.right - 7, top_lip.top + 4), 2)

        lower_band = pygame.Rect(body.x + 4, draw_rect.bottom - 18, body.width - 8, 12)
        pygame.draw.rect(surface, pipe_dark, lower_band, border_radius=3)
        pygame.draw.line(surface, pipe_light, (lower_band.left + 6, lower_band.top + 3), (lower_band.right - 6, lower_band.top + 3), 1)

        for seam_y in (draw_rect.y + 28, draw_rect.y + 49):
            pygame.draw.line(surface, pipe_dark, (body.left + 6, seam_y), (body.right - 6, seam_y), 2)

        valve_center = (draw_rect.centerx, draw_rect.y + 39)
        pygame.draw.circle(surface, rust, valve_center, 11)
        pygame.draw.circle(surface, pipe_dark, valve_center, 11, 2)
        pygame.draw.line(surface, pipe_dark, (valve_center[0] - 10, valve_center[1]), (valve_center[0] + 10, valve_center[1]), 3)
        pygame.draw.line(surface, pipe_dark, (valve_center[0], valve_center[1] - 10), (valve_center[0], valve_center[1] + 10), 3)

        spout = pygame.Rect(draw_rect.right - 25, draw_rect.y + 17, 22, 13)
        pygame.draw.rect(surface, pipe_dark, spout, border_radius=3)
        pygame.draw.rect(surface, pipe_mid, spout.inflate(-4, -4), border_radius=2)


class CeilingPipe:
    def __init__(self, x, top):
        self.rect = pygame.Rect(x, top, *MINING_PIPE_SIZE)

    def draw(self, surface, camera_x):
        draw_rect = self.rect.move(-camera_x, 0)
        if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
            return

        pipe_color = (43, 52, 57)
        pipe_mid = (62, 72, 76)
        pipe_dark = (18, 23, 26)
        pipe_light = (108, 118, 112)
        rust = (149, 75, 38)

        body = pygame.Rect(draw_rect.x + 7, draw_rect.y, draw_rect.width - 14, draw_rect.height - 13)
        pygame.draw.rect(surface, pipe_dark, body, border_radius=6)
        pygame.draw.rect(surface, pipe_color, body.inflate(-6, -6), border_radius=4)

        lip = pygame.Rect(draw_rect.x, draw_rect.bottom - 18, draw_rect.width, 18)
        pygame.draw.rect(surface, pipe_mid, lip, border_radius=6)
        pygame.draw.rect(surface, pipe_dark, lip, 3, border_radius=6)
        pygame.draw.line(surface, pipe_light, (lip.left + 7, lip.top + 4), (lip.right - 7, lip.top + 4), 2)

        for seam_y in (draw_rect.y + 18, draw_rect.y + 40):
            pygame.draw.line(surface, pipe_dark, (body.left + 6, seam_y), (body.right - 6, seam_y), 2)

        valve_center = (draw_rect.centerx, draw_rect.y + 32)
        pygame.draw.circle(surface, rust, valve_center, 10)
        pygame.draw.circle(surface, pipe_dark, valve_center, 10, 2)
        pygame.draw.line(surface, pipe_dark, (valve_center[0] - 9, valve_center[1]), (valve_center[0] + 9, valve_center[1]), 3)
        pygame.draw.line(surface, pipe_dark, (valve_center[0], valve_center[1] - 9), (valve_center[0], valve_center[1] + 9), 3)


class WallPipe:
    def __init__(self, right, bottom):
        self.rect = pygame.Rect(right - 118, bottom - 132, 118, 132)

    def draw(self, surface, camera_x):
        draw_rect = self.rect.move(-camera_x, 0)
        if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
            return

        pipe_color = (43, 52, 57)
        pipe_mid = (62, 72, 76)
        pipe_dark = (18, 23, 26)
        pipe_light = (108, 118, 112)
        rust = (149, 75, 38)

        body = pygame.Rect(draw_rect.x, draw_rect.y + 10, draw_rect.width, draw_rect.height - 20)
        pygame.draw.rect(surface, pipe_dark, body, border_radius=6)
        pygame.draw.rect(surface, pipe_color, body.inflate(-6, -6), border_radius=4)

        lip = pygame.Rect(draw_rect.left, draw_rect.y, 24, draw_rect.height)
        pygame.draw.rect(surface, pipe_mid, lip, border_radius=6)
        pygame.draw.rect(surface, pipe_dark, lip, 3, border_radius=6)
        pygame.draw.line(surface, pipe_light, (lip.left + 5, lip.top + 7), (lip.left + 5, lip.bottom - 7), 2)

        for seam_x in (draw_rect.x + 40, draw_rect.x + 76):
            pygame.draw.line(surface, pipe_dark, (seam_x, body.top + 6), (seam_x, body.bottom - 6), 2)

        valve_center = (draw_rect.x + 58, draw_rect.centery)
        pygame.draw.circle(surface, rust, valve_center, 10)
        pygame.draw.circle(surface, pipe_dark, valve_center, 10, 2)
        pygame.draw.line(surface, pipe_dark, (valve_center[0] - 9, valve_center[1]), (valve_center[0] + 9, valve_center[1]), 3)
        pygame.draw.line(surface, pipe_dark, (valve_center[0], valve_center[1] - 9), (valve_center[0], valve_center[1] + 9), 3)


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


class DeadMushroom:
    def __init__(self, x, bottom):
        self.rect = pygame.Rect(x, bottom - DEAD_MUSHROOM_SIZE[1], *DEAD_MUSHROOM_SIZE)
        self.state = "idle"
        self.melt_timer = 0

    def reset(self):
        self.state = "idle"
        self.melt_timer = 0

    def can_rejuvenate(self, player):
        trigger_rect = self.rect.inflate(10, 8)
        return self.state == "idle" and player.death_timer == 0 and player.rect.colliderect(trigger_rect)

    def rejuvenate(self):
        self.state = "melting"
        self.melt_timer = 46
        return BabyMushroom(self.rect.centerx, self.rect.bottom)

    def update(self):
        if self.state != "melting":
            return
        self.melt_timer -= 1
        if self.melt_timer <= 0:
            self.state = "spent"

    def draw(self, surface, camera_x, sprites):
        if self.state == "spent":
            return
        draw_rect = self.rect.move(-camera_x, 0)
        if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
            return
        draw_shadow(surface, draw_rect.centerx, draw_rect.bottom, draw_rect.width, 7)
        sprite = sprites.get("dead") if sprites else None
        if sprite:
            melt_progress = 0
            if self.state == "melting":
                melt_progress = 1 - self.melt_timer / 46
            height_scale = max(0.12, 1 - melt_progress * 0.86)
            width_scale = 1 + math.sin(melt_progress * math.pi) * 0.18
            alpha = round(255 * (1 - melt_progress * 0.55))
            dead_sprite = pygame.transform.smoothscale(
                sprite,
                (max(1, round(DEAD_MUSHROOM_SIZE[0] * width_scale)), max(1, round(DEAD_MUSHROOM_SIZE[1] * height_scale))),
            )
            dead_sprite.set_alpha(alpha)
            sprite_rect = dead_sprite.get_rect()
            sprite_rect.centerx = draw_rect.centerx
            sprite_rect.bottom = draw_rect.bottom + round(melt_progress * 6)
            surface.blit(dead_sprite, sprite_rect)
            return
        pygame.draw.ellipse(surface, (130, 94, 70), draw_rect)
        pygame.draw.line(surface, (78, 52, 43), draw_rect.midleft, draw_rect.midright, 3)


class BabyMushroom:
    def __init__(self, x, bottom):
        self.pos = pygame.Vector2(x, bottom)
        self.timer = 0
        self.spores_released = False
        self.rain_bonus_released = False
        self.rain_growth_timer = 0

    def update(self):
        self.timer += 1
        if self.rain_growth_timer > 0:
            self.rain_growth_timer += 1

    def ready_to_release_spores(self):
        return not self.spores_released and self.timer >= 34

    def release_spores(self):
        self.spores_released = True
        spore_count = 2 + ((round(self.pos.x) // 7) % 2)
        return self.make_spores(spore_count, 0.34)

    def release_rain_bonus_spores(self):
        if self.rain_bonus_released:
            return []
        self.rain_bonus_released = True
        self.rain_growth_timer = 1
        return self.make_spores(RAIN_BONUS_SPORES, 0.44)

    def make_spores(self, spore_count, spread):
        spores = []
        center_offset = (spore_count - 1) / 2
        for i in range(spore_count):
            angle = -math.pi / 2 + (i - center_offset) * spread
            speed = 1.45 + (i % 2) * 0.24
            spores.append(
                Spore(
                    self.pos.x + (i - center_offset) * 5,
                    self.pos.y - BABY_MUSHROOM_SIZE[1] + 12,
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                )
            )
        return spores

    def rain_trigger_rect(self):
        size_multiplier = self.size_multiplier()
        return pygame.Rect(
            round(self.pos.x - BABY_MUSHROOM_SIZE[0] * 0.45 * size_multiplier),
            round(self.pos.y - BABY_MUSHROOM_SIZE[1] * size_multiplier),
            round(BABY_MUSHROOM_SIZE[0] * 0.9 * size_multiplier),
            round(BABY_MUSHROOM_SIZE[1] * size_multiplier),
        )

    def size_multiplier(self):
        if not self.rain_bonus_released:
            return 1
        growth = min(1, self.rain_growth_timer / BABY_MUSHROOM_GROWTH_FRAMES)
        growth = 1 - (1 - growth) ** 3
        return 1 + BABY_MUSHROOM_RAIN_GROWTH_BONUS * growth

    def draw(self, surface, camera_x, sprites):
        sprite = sprites.get("baby") if sprites else None
        growth = min(1, self.timer / BABY_MUSHROOM_GROWTH_FRAMES)
        growth = 1 - (1 - growth) ** 3
        wobble = math.sin(min(1, self.timer / BABY_MUSHROOM_GROWTH_FRAMES) * math.pi) * 0.08
        rain_wobble = 0
        if self.rain_growth_timer > 0:
            rain_wobble = math.sin(min(1, self.rain_growth_timer / BABY_MUSHROOM_GROWTH_FRAMES) * math.pi) * 0.06
        size_multiplier = self.size_multiplier()
        scale_x = (0.18 + growth * 0.82 + wobble + rain_wobble) * size_multiplier
        scale_y = (0.12 + growth * 0.88) * size_multiplier
        draw_bottom = round(self.pos.y + BABY_MUSHROOM_GROUND_OFFSET)
        if sprite:
            width = max(1, round(BABY_MUSHROOM_SIZE[0] * scale_x))
            height = max(1, round(BABY_MUSHROOM_SIZE[1] * scale_y))
            baby_sprite = pygame.transform.smoothscale(sprite, (width, height))
            draw_rect = baby_sprite.get_rect()
            draw_rect.centerx = round(self.pos.x - camera_x)
            draw_rect.bottom = draw_bottom
            surface.blit(baby_sprite, draw_rect)
            return
        fallback_rect = pygame.Rect(0, 0, 24, 28)
        fallback_rect.centerx = round(self.pos.x - camera_x)
        fallback_rect.width = max(1, round(fallback_rect.width * scale_x))
        fallback_rect.height = max(1, round(fallback_rect.height * scale_y))
        fallback_rect.bottom = draw_bottom
        pygame.draw.ellipse(surface, (232, 116, 54), fallback_rect.inflate(8, -8))
        pygame.draw.rect(surface, (250, 220, 150), fallback_rect.inflate(-8, 0), border_radius=5)


class Spore:
    def __init__(self, x, y, vx, vy):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(vx, vy)
        self.rect = pygame.Rect(0, 0, SPORE_SIZE, SPORE_SIZE)
        self.rect.center = (round(x), round(y))
        self.timer = 0
        self.duration = 76
        self.done = False

    def update(self):
        if self.done:
            return
        self.timer += 1
        self.vel.y -= 0.012
        self.vel.x *= 0.992
        self.pos += self.vel
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        self.done = self.timer >= self.duration

    def draw(self, surface, camera_x, sprites):
        if self.done:
            return
        sprite = sprites.get("spore") if sprites else None
        bob = math.sin(self.timer * 0.18) * 2
        fade = max(0, 1 - self.timer / self.duration)
        if sprite:
            spore_sprite = pygame.transform.smoothscale(sprite, (SPORE_SIZE, SPORE_SIZE))
            spore_sprite.set_alpha(round(255 * fade))
            draw_rect = spore_sprite.get_rect(center=(round(self.pos.x - camera_x), round(self.pos.y + bob)))
            surface.blit(spore_sprite, draw_rect)
            return
        color = (255, 242, 160)
        pygame.draw.circle(surface, color, (round(self.pos.x - camera_x), round(self.pos.y + bob)), max(1, round(5 * fade)))


class AirGust:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.timer = 28
        self.duration = 28
        self.done = False

    def update(self):
        self.timer -= 1
        self.pos.y += 0.3
        self.done = self.timer <= 0

    def draw(self, surface, camera_x):
        progress = 1 - self.timer / self.duration
        alpha = max(0, self.timer / self.duration)
        center_x = round(self.pos.x - camera_x)
        center_y = round(self.pos.y)
        for i in range(3):
            width = round(24 + progress * 32 + i * 9)
            height = round(8 + i * 3)
            rect = pygame.Rect(0, 0, width, height)
            rect.center = (center_x, center_y + i * 5)
            color = (235, 250, 255, round(155 * alpha))
            gust = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(gust, color, gust.get_rect(), 2)
            surface.blit(gust, rect)


class RainCloud:
    def __init__(self, start_x, start_y, target_x, target_y, rain_bottom):
        self.start_pos = pygame.Vector2(start_x, start_y)
        self.target_pos = pygame.Vector2(target_x, target_y)
        self.rain_bottom = rain_bottom
        self.timer = RAIN_CLOUD_FRAMES
        self.duration = RAIN_CLOUD_FRAMES
        self.done = False

    def update(self):
        self.timer -= 1
        self.done = self.timer <= 0

    def progress(self):
        return 1 - self.timer / self.duration

    def rise_progress(self):
        return min(1, self.progress() * self.duration / RAIN_CLOUD_RISE_FRAMES)

    def current_pos(self):
        progress = self.rise_progress()
        eased = 1 - (1 - progress) ** 3
        return self.start_pos.lerp(self.target_pos, eased)

    def cloud_scale(self):
        progress = self.rise_progress()
        eased = 1 - (1 - progress) ** 3
        return 0.125 + 0.875 * eased

    def rain_rect(self):
        pos = self.current_pos()
        scale = self.cloud_scale()
        width = RAIN_AREA_WIDTH * scale
        return pygame.Rect(
            round(pos.x - width / 2),
            round(pos.y + 28 * scale),
            round(width),
            max(1, round(self.rain_bottom - pos.y - 28 * scale)),
        )

    def draw_raindrop(self, surface, x, y, size, alpha):
        drop = pygame.Surface((size * 2, size * 3), pygame.SRCALPHA)
        center_x = size
        pygame.draw.polygon(
            drop,
            (125, 195, 248, alpha),
            ((center_x, 0), (round(size * 0.35), round(size * 1.45)), (round(size * 1.65), round(size * 1.45))),
        )
        pygame.draw.ellipse(drop, (82, 158, 232, alpha), (round(size * 0.28), round(size * 0.9), round(size * 1.44), round(size * 1.85)))
        pygame.draw.ellipse(drop, (225, 246, 255, round(alpha * 0.72)), (round(size * 0.62), round(size * 0.95), max(2, round(size * 0.36)), max(2, round(size * 0.48))))
        surface.blit(drop, drop.get_rect(center=(round(x), round(y))))

    def draw(self, surface, camera_x, cloud_sprites=None):
        fade = max(0, min(1, self.timer / 34, self.progress() * self.duration / 18))
        scale = self.cloud_scale()
        pos = self.current_pos()
        x = round(pos.x - camera_x)
        y = round(pos.y)
        cloud_alpha = round(230 * fade)
        if cloud_sprites:
            sprite = cloud_sprites[3 % len(cloud_sprites)]
            width = max(1, round(RAIN_CLOUD_WIDTH * scale))
            height = max(1, round(sprite.get_height() * (width / sprite.get_width())))
            cloud = pygame.transform.smoothscale(sprite, (width, height))
            cloud.set_alpha(cloud_alpha)
            surface.blit(cloud, cloud.get_rect(center=(x, y)))
        else:
            cloud = pygame.Surface((round(RAIN_CLOUD_WIDTH * scale), round(96 * scale)), pygame.SRCALPHA)
            for cx, cy, radius in ((52, 49, 36), (98, 34, 50), (150, 50, 40), (104, 65, 58)):
                pygame.draw.circle(cloud, (235, 242, 246, cloud_alpha), (round(cx * scale), round(cy * scale)), round(radius * scale))
            surface.blit(cloud, cloud.get_rect(center=(x, y)))

        rain_alpha = round(220 * fade * scale)
        rain_top = y + round(30 * scale)
        rain_bottom = min(round(self.rain_bottom), SCREEN_HEIGHT + 20)
        if rain_alpha <= 0 or rain_bottom <= rain_top:
            return
        rain_width = RAIN_AREA_WIDTH * scale
        for i in range(16):
            column = (i + 0.5) / 16
            base_x = x - rain_width / 2 + rain_width * column
            fall_span = max(1, rain_bottom - rain_top)
            fall_phase = ((self.duration - self.timer) * (3.4 + (i % 4) * 0.33) + i * 31) % fall_span
            drop_y = rain_top + fall_phase
            sway = math.sin((self.duration - self.timer + i * 13) * 0.12) * 4
            drop_size = 4 + (i % 3)
            self.draw_raindrop(surface, base_x + sway, drop_y, drop_size, rain_alpha)


class FirePop:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.timer = 18
        self.duration = 18
        self.done = False

    def update(self):
        self.timer -= 1
        self.done = self.timer <= 0

    def draw(self, surface, camera_x):
        progress = 1 - self.timer / self.duration
        alpha = max(0, round(210 * self.timer / self.duration))
        center = (round(self.pos.x - camera_x), round(self.pos.y))
        radius = round(7 + progress * 26)
        pop = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
        pop_center = (pop.get_width() // 2, pop.get_height() // 2)
        pygame.draw.circle(pop, (255, 136, 48, alpha), pop_center, radius, 4)
        pygame.draw.circle(pop, (255, 222, 96, round(alpha * 0.65)), pop_center, max(2, round(radius * 0.38)))
        for i in range(6):
            angle = math.tau * i / 6 + progress * 0.9
            start = (
                pop_center[0] + round(math.cos(angle) * radius * 0.35),
                pop_center[1] + round(math.sin(angle) * radius * 0.35),
            )
            end = (
                pop_center[0] + round(math.cos(angle) * radius * 0.9),
                pop_center[1] + round(math.sin(angle) * radius * 0.9),
            )
            pygame.draw.line(pop, (255, 238, 156, alpha), start, end, 2)
        surface.blit(pop, pop.get_rect(center=center))


class Fireball:
    def __init__(self, x, y, direction):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(FIREBALL_SPEED * direction, 0)
        self.rect = pygame.Rect(0, 0, FIREBALL_SIZE, FIREBALL_SIZE)
        self.rect.center = (round(x), round(y))
        self.timer = 150
        self.done = False

    def update(self, blockers, enemies, effects, fire_pops):
        if self.done:
            return
        self.timer -= 1
        self.pos += self.vel
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if self.timer <= 0:
            self.done = True
            return
        for blocker in blockers:
            if self.rect.colliderect(blocker):
                fire_pops.append(FirePop(self.rect.centerx, self.rect.centery))
                self.done = True
                return
        for enemy in enemies:
            if enemy.alive and enemy.defeat_timer == 0 and enemy.blast_timer == 0 and self.rect.colliderect(enemy.rect):
                enemy.blast_away(1 if self.vel.x >= 0 else -1)
                fire_pops.append(FirePop(enemy.rect.centerx, enemy.rect.centery))
                effects.append(BurstEffect(enemy.rect.centerx, enemy.rect.centery, (255, 108, 81), 8))
                self.done = True
                return

    def draw(self, surface, camera_x):
        draw_x = round(self.pos.x - camera_x)
        draw_y = round(self.pos.y)
        glow_radius = FIREBALL_SIZE + 8
        glow = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 112, 42, 80), (glow_radius, glow_radius), glow_radius)
        surface.blit(glow, (draw_x - glow_radius, draw_y - glow_radius))
        pygame.draw.circle(surface, (255, 92, 42, 185), (draw_x, draw_y), FIREBALL_SIZE // 2)
        pygame.draw.circle(surface, (255, 214, 92, 145), (draw_x - 3, draw_y - 3), FIREBALL_SIZE // 3)


class ElementStone:
    def __init__(self, element_id, color, center):
        self.element_id = element_id
        self.color = color
        self.rect = pygame.Rect(0, 0, ELEMENT_STONE_SIZE, ELEMENT_STONE_SIZE)
        self.rect.center = center
        self.collected = False

    def reset(self, element_id=None, color=None):
        if element_id and color:
            self.element_id = element_id
            self.color = color
        self.collected = False

    def update(self, player, active_elements):
        if self.collected or not self.rect.colliderect(player.rect):
            return False
        self.collected = True
        active_elements.add(self.element_id)
        return True

    def draw(self, surface, camera_x, ticks):
        if self.collected:
            return
        draw_rect = self.rect.move(-camera_x, 0)
        pulse = 1 + math.sin(ticks * 0.006) * 0.08
        radius = round((ELEMENT_STONE_SIZE // 2) * pulse)
        glow_radius = radius + 8
        glow = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 75), (glow_radius, glow_radius), glow_radius)
        surface.blit(glow, (draw_rect.centerx - glow_radius, draw_rect.centery - glow_radius))
        pygame.draw.circle(surface, self.color, draw_rect.center, radius)
        pygame.draw.circle(surface, (255, 232, 128), draw_rect.center, radius, 3)
        pygame.draw.circle(surface, (255, 255, 245), (draw_rect.centerx - 5, draw_rect.centery - 6), max(2, radius // 4))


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
        pygame.Rect(500, 470, 120, 24),
        pygame.Rect(1110, 360, 210, 24),
        pygame.Rect(1810, 450, 135, 24),
        pygame.Rect(2380, 320, 250, 24),
        pygame.Rect(3090, 490, 115, 24),
        pygame.Rect(3670, 390, 185, 24),
        pygame.Rect(4380, 280, 230, 24),
        pygame.Rect(5030, 450, 145, 24),
        pygame.Rect(5650, 360, 175, 24),
    ]

    dead_mushrooms = [
        DeadMushroom(330, GROUND_Y),
        DeadMushroom(1260, GROUND_Y),
        DeadMushroom(2220, GROUND_Y),
        DeadMushroom(3360, GROUND_Y),
        DeadMushroom(4580, GROUND_Y),
        DeadMushroom(5940, GROUND_Y),
    ]

    mining_pipes = [
        MiningPipe(780, GROUND_Y),
        MiningPipe(1680, GROUND_Y),
        MiningPipe(2860, GROUND_Y),
        MiningPipe(4220, GROUND_Y),
        MiningPipe(5480, GROUND_Y),
    ]

    enemies = [
        Enemy(940, 560, -1),
        Enemy(2060, 560, -1),
        Enemy(3440, 560, -1),
        Enemy(4900, 560, -1),
    ]

    goal = pygame.Rect(7050, GROUND_Y - 360, 270, 360)
    return platforms, dead_mushrooms, enemies, mining_pipes, goal


def make_underground_room():
    room = UNDERGROUND_ROOM
    platforms = [
        pygame.Rect(0, 0, UNDERGROUND_WIDTH, room.top),
        pygame.Rect(0, room.bottom, UNDERGROUND_WIDTH, SCREEN_HEIGHT - room.bottom),
        pygame.Rect(0, room.top, room.left, room.height),
        pygame.Rect(room.right, room.top, UNDERGROUND_WIDTH - room.right, room.height),
    ]
    entry_pipe = CeilingPipe(room.left + 105, room.top)
    exit_pipe = WallPipe(room.right, room.bottom)
    enemies = [
        Enemy(room.left + 360, room.bottom - ENEMY_SIZE[1], -1),
        Enemy(room.left + 700, room.bottom - ENEMY_SIZE[1], 1),
    ]
    spawn = (entry_pipe.rect.centerx - PLAYER_SIZE[0] // 2, entry_pipe.rect.bottom + 2)
    return platforms, enemies, entry_pipe, exit_pipe, spawn


def reset_world(player, dead_mushrooms, enemies):
    player.reset_position()
    for mushroom in dead_mushrooms:
        mushroom.reset()
    for enemy in enemies:
        enemy.reset()


def reset_enemies(enemies):
    for enemy in enemies:
        enemy.reset()


def player_is_on_pipe(player, pipe):
    inner_left = pipe.rect.left + pipe.rect.width * 0.25
    inner_right = pipe.rect.right - pipe.rect.width * 0.25
    horizontal_overlap = inner_left <= player.rect.centerx <= inner_right
    vertical_contact = abs(player.rect.bottom - pipe.rect.top) <= 3
    return player.on_ground and horizontal_overlap and vertical_contact


def player_is_under_pipe(player, pipe):
    horizontal_overlap = player.rect.right > pipe.rect.left + 8 and player.rect.left < pipe.rect.right - 8
    return player.on_ground and horizontal_overlap and player.rect.top > pipe.rect.bottom


def player_is_entering_wall_pipe(player, pipe):
    vertical_overlap = player.rect.bottom > pipe.rect.top + 8 and player.rect.top < pipe.rect.bottom - 8
    horizontal_contact = player.rect.right >= pipe.rect.left - 4 and player.rect.left < pipe.rect.right
    return player.on_ground and vertical_overlap and horizontal_contact


def handle_enemy_collisions(player, previous_player_rect, enemies, effects, sounds):
    if player.death_timer > 0:
        return
    for enemy in enemies:
        if not enemy.alive or enemy.defeat_timer > 0 or enemy.blast_timer > 0 or not player.rect.colliderect(enemy.rect):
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


def draw_repeating_texture(surface, image, dest_rect, tile_height=None):
    if not image or dest_rect.width <= 0 or dest_rect.height <= 0:
        return
    tile_height = tile_height or dest_rect.height
    tile_width = max(1, round(image.get_width() * tile_height / image.get_height()))
    tile = pygame.transform.smoothscale(image, (tile_width, tile_height))
    saved_clip = surface.get_clip()
    surface.set_clip(dest_rect.clip(surface.get_rect()))
    first_x = dest_rect.left + math.floor((0 - dest_rect.left) / tile_width) * tile_width
    first_y = dest_rect.top + math.floor((0 - dest_rect.top) / tile_height) * tile_height
    y = first_y
    while y < dest_rect.bottom:
        x = first_x
        while x < dest_rect.right:
            surface.blit(tile, (x, y))
            x += tile_width
        y += tile_height
    surface.set_clip(saved_clip)


def draw_platform(surface, rect, camera_x, scenery, environment_sprites=None):
    draw_rect = rect.move(-camera_x, 0)
    if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
        return

    if environment_sprites and environment_sprites.get("grass") and environment_sprites.get("dirt"):
        grass = environment_sprites["grass"]
        dirt = environment_sprites["dirt"]
        if rect.width >= LEVEL_WIDTH:
            grass_height = min(PLATFORM_ART_HEIGHT, rect.height)
            grass_rect = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, grass_height)
            dirt_top = draw_rect.y + round(30 * (PLATFORM_ART_HEIGHT / 72))
            dirt_rect = pygame.Rect(draw_rect.x, dirt_top, draw_rect.width, draw_rect.bottom - dirt_top)
            draw_repeating_texture(surface, dirt, dirt_rect, 88)
            draw_repeating_texture(surface, grass, grass_rect, grass_height)
            return

        grass_height = PLATFORM_ART_HEIGHT
        visual_rect = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, grass_height)
        dirt_top = draw_rect.y + round(26 * (PLATFORM_ART_HEIGHT / 72))
        if dirt_top < visual_rect.bottom:
            dirt_rect = pygame.Rect(draw_rect.x, dirt_top, draw_rect.width, visual_rect.bottom - dirt_top)
            draw_repeating_texture(surface, dirt, dirt_rect, 46)
        draw_repeating_texture(surface, grass, visual_rect, grass_height)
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


def hill_sprite_size(sprite, radius, speed):
    visible_height = round(radius * (0.78 if speed <= 0.2 else 0.72))
    target_height = max(1, visible_height + BACKGROUND_HILL_GROUND_BLEED)
    target_width = max(1, round(sprite.get_width() * target_height / sprite.get_height() * 2.25))
    return target_width, target_height


def hill_bottom_y(base_y, radius, speed):
    return base_y + round(radius * (0.66 if speed <= 0.2 else 0.58)) + BACKGROUND_HILL_GROUND_BLEED


def hill_sprite_rect(sprite, center_x, bottom_y, radius, speed):
    target_width, target_height = hill_sprite_size(sprite, radius, speed)
    rect = pygame.Rect(0, 0, target_width, target_height)
    rect.centerx = round(center_x)
    rect.bottom = round(bottom_y)
    return rect


def draw_background_hill(surface, sprite, center_x, bottom_y, radius, speed):
    target_width, target_height = hill_sprite_size(sprite, radius, speed)
    hill = pygame.transform.smoothscale(sprite, (target_width, target_height))
    rect = hill.get_rect()
    rect.centerx = round(center_x)
    rect.bottom = round(bottom_y)
    surface.blit(hill, rect)


def hill_surface_y(sprite, center_x, bottom_y, radius, speed, world_x):
    rect = hill_sprite_rect(sprite, center_x, bottom_y, radius, speed)
    local_x = max(0, min(rect.width - 1, round(world_x - rect.left)))
    target_width, target_height = rect.size
    scaled = pygame.transform.smoothscale(sprite, (target_width, target_height))
    for local_y in range(target_height):
        if scaled.get_at((local_x, local_y)).a > 18:
            return rect.top + local_y + 3
    return rect.bottom


def draw_background(surface, camera_x, scenery, environment_sprites=None, nature_sprites=None):
    for y in range(SCREEN_HEIGHT):
        amount = y / SCREEN_HEIGHT
        pygame.draw.line(surface, lerp_color(SKY_TOP, SKY_BOTTOM, amount), (0, y), (SCREEN_WIDTH, y))

    hill_sprites = environment_sprites.get("hills") if environment_sprites else None
    for index, (x, base_y, radius, color, speed) in enumerate(scenery["hills"]):
        draw_x = (x - camera_x * speed) % (LEVEL_WIDTH + 600) - 300
        if hill_sprites:
            draw_background_hill(surface, hill_sprites[index % len(hill_sprites)], draw_x, hill_bottom_y(base_y, radius, speed), radius, speed)
        else:
            pygame.draw.circle(surface, color, (round(draw_x), base_y + radius), radius)
        draw_background_trees(surface, camera_x, scenery, environment_sprites, nature_sprites, index)

    wind_offset = pygame.time.get_ticks() / 1000
    for cloud in scenery["clouds"]:
        wrap_width = LEVEL_WIDTH + 700
        x = (cloud["x"] - wind_offset * cloud["drift_speed"] - camera_x * cloud["speed"]) % wrap_width - 350
        cloud_sprites = environment_sprites.get("clouds") if environment_sprites else None
        draw_cloud(surface, round(x), cloud["y"], cloud["scale"], cloud_sprites, cloud["index"], cloud["alpha"])


def draw_scaled_sprite(surface, sprite, center_x, bottom_y, scale=1, alpha=None):
    if not sprite:
        return
    width = max(1, round(sprite.get_width() * scale))
    height = max(1, round(sprite.get_height() * scale))
    scaled = pygame.transform.smoothscale(sprite, (width, height))
    if alpha is not None:
        scaled.set_alpha(alpha)
    rect = scaled.get_rect()
    rect.centerx = round(center_x)
    rect.bottom = round(bottom_y)
    surface.blit(scaled, rect)


def draw_background_trees(surface, camera_x, scenery, environment_sprites=None, nature_sprites=None, hill_index=None):
    if not nature_sprites or not nature_sprites.get("trees"):
        return
    trees = nature_sprites["trees"]
    hill_sprites = environment_sprites.get("hills") if environment_sprites else None
    for tree in scenery.get("background_trees", []):
        if hill_index is not None and tree.get("hill_index") != hill_index:
            continue
        sprite = trees[tree["index"] % len(trees)]
        if hill_sprites and "hill_index" in tree:
            hill = scenery["hills"][tree["hill_index"]]
            hill_x, base_y, radius, _color, speed = hill
            hill_draw_x = (hill_x - camera_x * speed) % (LEVEL_WIDTH + 600) - 300
            tree_x = hill_draw_x + tree["offset"]
            hill_sprite = hill_sprites[tree["hill_index"] % len(hill_sprites)]
            bottom_y = hill_surface_y(hill_sprite, hill_draw_x, hill_bottom_y(base_y, radius, speed), radius, speed, tree_x) + BACKGROUND_TREE_HILL_SINK
            draw_scaled_sprite(surface, sprite, tree_x, bottom_y, tree["scale"], 210)
        else:
            draw_x = (tree["x"] - camera_x * tree["speed"]) % (LEVEL_WIDTH + 600) - 300
            draw_scaled_sprite(surface, sprite, draw_x, tree["bottom"], tree["scale"], 210)


def draw_foreground_nature(surface, camera_x, scenery, nature_sprites=None):
    if not nature_sprites:
        return
    for item in scenery.get("foreground_nature", []):
        sprites = nature_sprites.get(item["group"], [])
        if not sprites:
            continue
        sprite = sprites[item["index"] % len(sprites)]
        draw_x = item["x"] - camera_x
        if draw_x < -420 or draw_x > SCREEN_WIDTH + 420:
            continue
        draw_scaled_sprite(surface, sprite, draw_x, item["bottom"], item["scale"])


def draw_ground_tuft_layer(surface, camera_x, scenery, nature_sprites=None):
    if not nature_sprites or not nature_sprites.get("grass"):
        return
    grass_sprites = nature_sprites["grass"]
    for tuft in scenery.get("ground_tufts", []):
        draw_x = tuft["x"] - camera_x
        if draw_x < -120 or draw_x > SCREEN_WIDTH + 120:
            continue
        sprite = grass_sprites[tuft["index"] % len(grass_sprites)]
        draw_scaled_sprite(surface, sprite, draw_x, tuft["bottom"], tuft["scale"])


def draw_tree_of_life(surface, goal, camera_x, nature_sprites=None, emerge_progress=0):
    sprite = nature_sprites.get("tree_of_life") if nature_sprites else None
    if not sprite or emerge_progress <= 0:
        return
    height = goal.height
    scale = height / sprite.get_height()
    width = round(sprite.get_width() * scale)
    tree = pygame.transform.smoothscale(sprite, (width, height))
    eased = 1 - (1 - min(1, emerge_progress)) ** 3
    rect = tree.get_rect()
    rect.centerx = round(goal.centerx - camera_x)
    rect.bottom = round(GROUND_Y + height * (1 - eased))
    surface.blit(tree, rect)


def draw_tree_of_life_base_tufts(surface, goal, camera_x, nature_sprites=None, emerge_progress=0):
    if not nature_sprites or emerge_progress <= 0 or len(nature_sprites.get("grass", [])) < 5:
        return
    tuft = nature_sprites["grass"][4]
    eased = 1 - (1 - min(1, emerge_progress)) ** 3
    alpha = round(220 * eased)
    center_x = goal.centerx - camera_x
    for offset, scale, rise in ((-210, 0.82, 8), (-96, 0.78, 12), (0, 1.05, 0), (108, 0.86, 10), (224, 0.76, 7)):
        draw_scaled_sprite(surface, tuft, center_x + offset, GROUND_Y + 22 - rise * eased, scale, alpha)


def draw_dirt_fill(surface, rect, environment_sprites=None):
    if environment_sprites and environment_sprites.get("dirt"):
        draw_repeating_texture(surface, environment_sprites["dirt"], rect, 96)
        return
    pygame.draw.rect(surface, DIRT, rect)
    for y in range(rect.top + 7, rect.bottom, 16):
        pygame.draw.line(surface, (112, 70, 43), (rect.left, y), (rect.right, y), 1)
    for x in range(rect.left + 16, rect.right, 58):
        pygame.draw.circle(surface, (103, 66, 45), (x, rect.top + ((x * 11) % max(1, rect.height))), 2)


def draw_underground_room(surface, environment_sprites=None):
    draw_dirt_fill(surface, surface.get_rect(), environment_sprites)
    room = UNDERGROUND_ROOM
    chamber = room.inflate(-6, -6)
    pygame.draw.rect(surface, (78, 54, 42), chamber, border_radius=10)
    pygame.draw.rect(surface, (99, 66, 46), chamber, 5, border_radius=10)
    floor = pygame.Rect(room.left, room.bottom - 20, room.width, 20)
    pygame.draw.rect(surface, (116, 74, 48), floor)
    pygame.draw.line(surface, (151, 98, 58), (floor.left, floor.top + 2), (floor.right, floor.top + 2), 3)
    for x in range(floor.left + 18, floor.right, 46):
        pygame.draw.circle(surface, (82, 51, 35), (x, floor.top + 11), 3)


def draw_cloud(surface, x, y, scale, cloud_sprites=None, cloud_index=0, alpha=220):
    if cloud_sprites:
        sprite = cloud_sprites[cloud_index % len(cloud_sprites)]
        width = max(1, round(sprite.get_width() * scale * 0.55))
        height = max(1, round(sprite.get_height() * scale * 0.55))
        scaled = pygame.transform.smoothscale(sprite, (width, height))
        scaled.set_alpha(alpha)
        rect = scaled.get_rect(center=(x, y))
        surface.blit(scaled, rect)
        return

    pieces = [(-32, 8, 21), (0, 0, 30), (34, 8, 23), (64, 14, 16)]
    for dx, dy, radius in pieces:
        pygame.draw.circle(surface, (198, 221, 230), (round(x + dx * scale), round(y + dy * scale + 8)), round(radius * scale))
    for dx, dy, radius in pieces:
        pygame.draw.circle(surface, (244, 251, 255), (round(x + dx * scale), round(y + dy * scale)), round(radius * scale))
    pygame.draw.circle(surface, (255, 255, 255), (round(x - 8 * scale), round(y - 8 * scale)), round(10 * scale))


def draw_refinery_goal(surface, goal, camera_x, environment_sprites=None, sink_progress=0):
    refinery = environment_sprites.get("refinery") if environment_sprites else None
    if refinery:
        height = goal.height
        width = max(1, round(refinery.get_width() * height / refinery.get_height()))
        sprite = pygame.transform.smoothscale(refinery, (width, height))
        dest = sprite.get_rect()
        dest.centerx = round(goal.centerx - camera_x)
        dest.bottom = goal.bottom + 5
        if sink_progress <= 0:
            surface.blit(sprite, dest)
            return

        saved_clip = surface.get_clip()
        surface.set_clip(pygame.Rect(0, 0, SCREEN_WIDTH, GROUND_Y))
        strip_height = 8
        for source_y in range(0, sprite.get_height(), strip_height):
            source_rect = pygame.Rect(0, source_y, sprite.get_width(), min(strip_height, sprite.get_height() - source_y))
            top_ratio = source_y / sprite.get_height()
            local = max(0, min(1, (sink_progress - top_ratio * 0.38) / 0.62))
            eased = local * local * (3 - 2 * local)
            offset_y = round(eased * (sprite.get_height() + 36))
            surface.blit(sprite, (dest.x, dest.y + source_y + offset_y), source_rect)
        surface.set_clip(saved_clip)
        return

    draw_goal(surface, goal, camera_x)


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
    label = f"Spores: {player.coins}   Lives: {player.lives}   Size: {size_label}   Laps: {player.finished_laps}"
    text = font.render(label, True, TEXT)
    surface.blit(text, (20, 16))


def draw_liquid_fill(surface, rect, color, fill_ratio, ticks):
    if fill_ratio <= 0:
        return
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    center = (rect.width // 2, round(rect.height * 0.51))
    radius = round(rect.width * 0.35)
    max_liquid_height = radius * 2 * 0.34
    liquid_height = max(1, round(max_liquid_height * fill_ratio))
    fill_y = center[1] + radius - liquid_height
    liquid_rect = pygame.Rect(center[0] - radius, fill_y, radius * 2, liquid_height + 2)
    saved_clip = layer.get_clip()
    layer.set_clip(liquid_rect)
    pygame.draw.circle(layer, (*color, 220), center, radius)
    layer.set_clip(saved_clip)

    wave = pygame.Surface(rect.size, pygame.SRCALPHA)
    wave_points = []
    for i in range(17):
        x = liquid_rect.left + round(i * liquid_rect.width / 16)
        y = fill_y + round(math.sin(ticks * 0.006 + i * 0.72) * 2)
        wave_points.append((x, y))
    wave_points.extend([(liquid_rect.right, center[1] + radius + 2), (liquid_rect.left, center[1] + radius + 2)])
    pygame.draw.polygon(wave, (*lerp_color(color, (255, 255, 255), 0.22), 190), wave_points)
    mask = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), center, radius)
    wave.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    layer.blit(wave, (0, 0))
    pygame.draw.ellipse(layer, (*lerp_color(color, (255, 255, 255), 0.55), 120), liquid_rect.inflate(-round(radius * 0.42), -max(1, liquid_height // 2)), 2)
    surface.blit(layer, rect)


def hud_charge_ratio(cooldown):
    if cooldown <= 0:
        return 1
    elapsed = ABILITY_COOLDOWN_FRAMES - cooldown
    if elapsed < ABILITY_DRAIN_FRAMES:
        return max(0, 1 - elapsed / ABILITY_DRAIN_FRAMES)
    refill_elapsed = elapsed - ABILITY_DRAIN_FRAMES
    refill_frames = max(1, ABILITY_COOLDOWN_FRAMES - ABILITY_DRAIN_FRAMES)
    return max(0, min(1, refill_elapsed / refill_frames))


def draw_element_hud(surface, active_elements, ability_cooldowns=None, hud_sprites=None, ticks=0):
    if hud_sprites and hud_sprites.get("disabled") and hud_sprites.get("bronze"):
        orb_height = 54
        gap = 10
        frame_cache = {}
        for frame_name in ("disabled", "bronze", "silver", "gold"):
            sprite = hud_sprites.get(frame_name)
            if sprite:
                frame_cache[frame_name] = pygame.transform.smoothscale(
                    sprite,
                    (round(sprite.get_width() * orb_height / sprite.get_height()), orb_height),
                )
        orb_width = frame_cache["bronze"].get_width()
        total_width = len(ELEMENTS) * orb_width + (len(ELEMENTS) - 1) * gap
        start_x = SCREEN_WIDTH - total_width - 18
        top = 9
        for index, (element_id, color) in enumerate(ELEMENTS):
            frame_name = "bronze" if element_id in active_elements else "disabled"
            frame = frame_cache[frame_name]
            rect = frame.get_rect(topleft=(start_x + index * (orb_width + gap), top))
            if element_id in active_elements:
                cooldown = ability_cooldowns.get(element_id, 0) if ability_cooldowns else 0
                draw_liquid_fill(surface, rect, color, hud_charge_ratio(cooldown), ticks)
            surface.blit(frame, rect)
        return

    radius = 15
    gap = 14
    total_width = len(ELEMENTS) * radius * 2 + (len(ELEMENTS) - 1) * gap
    start_x = SCREEN_WIDTH - total_width - 22
    y = 31
    for index, (element_id, color) in enumerate(ELEMENTS):
        center = (start_x + radius + index * (radius * 2 + gap), y)
        pygame.draw.circle(surface, (8, 8, 10), center, radius)
        if element_id in active_elements:
            cooldown = ability_cooldowns.get(element_id, 0) if ability_cooldowns else 0
            fill_ratio = hud_charge_ratio(cooldown)
            if fill_ratio > 0:
                diameter = radius * 2
                fill_layer = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
                pygame.draw.circle(fill_layer, color, (radius, radius), radius)
                visible_height = max(1, round(diameter * fill_ratio / 3))
                source_rect = pygame.Rect(0, diameter - visible_height, diameter, visible_height)
                surface.blit(fill_layer, (center[0] - radius, center[1] + radius - visible_height), source_rect)
        pygame.draw.circle(surface, (184, 122, 60), center, radius, 3)


def draw_character_select(surface, scenery, hero_sprites, selected_index, title_font, font, ticks, environment_sprites=None, nature_sprites=None, message=None):
    draw_background(surface, 0, scenery, environment_sprites, nature_sprites)
    ground_preview = pygame.Rect(0, GROUND_Y, LEVEL_WIDTH, SCREEN_HEIGHT - GROUND_Y)
    draw_platform(surface, ground_preview, 0, scenery, environment_sprites)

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
    enemy_sprites = load_enemy_sprites()
    restoration_sprites = load_restoration_sprites()
    environment_sprites = load_environment_sprites()
    nature_sprites = load_nature_sprites()
    hud_sprites = load_hud_sprites()
    selected_hero = 0
    player_sprites = hero_sprites[selected_hero]
    game_state = "select"
    select_message = None

    platforms, dead_mushrooms, enemies, mining_pipes, goal = make_level()
    underground_platforms, underground_enemies, underground_entry_pipe, underground_exit_pipe, underground_spawn = make_underground_room()
    surface_entry_pipe = mining_pipes[1]
    surface_exit_pipe = mining_pipes[2]
    surface_return_spawn = (
        surface_exit_pipe.rect.centerx - PLAYER_SIZE[0] // 2,
        surface_exit_pipe.rect.top - PLAYER_SIZE[1],
    )
    surface_colliders = platforms + [pipe.rect for pipe in mining_pipes]
    underground_colliders = underground_platforms + [underground_exit_pipe.rect]
    scenery = make_scenery()
    player = Player(70, GROUND_Y - PLAYER_SIZE[1])
    camera_x = 0
    shake_timer = 0
    effects = []
    banners = []
    baby_mushrooms = []
    spores = []
    air_gusts = []
    rain_clouds = []
    fireballs = []
    fire_pops = []
    active_elements = set()
    ability_cooldowns = {element_id: 0 for element_id, _ in ELEMENTS}
    element_stone = None
    level_complete_timer = 0
    area = "surface"
    transition_from = None
    transition_target = None
    transition_timer = 0
    transition_switched = False
    transition_surface_camera_x = 0
    transition_direction = "down"
    transition_start_player_x = 0

    def level_complete_elapsed():
        return max(0, LEVEL_COMPLETE_TOTAL_FRAMES - level_complete_timer)

    def level_complete_sink_progress():
        if level_complete_timer <= 0:
            return 0
        return min(1, level_complete_elapsed() / REFINERY_SINK_FRAMES)

    def level_complete_exit_progress():
        elapsed = level_complete_elapsed() - REFINERY_SINK_FRAMES - LEVEL_COMPLETE_WAIT_FRAMES
        return max(0, min(1, elapsed / LEVEL_COMPLETE_EXIT_FRAMES))

    def place_player(position):
        player.rect.topleft = (round(position[0]), round(position[1]))
        player.vel.update(0, 0)
        player.on_ground = False
        player.ground_pounding = False
        player.glide_timer = 0
        player.flap_timer = 0
        player.double_jump_available = True

    def clamp_surface_camera(target_x):
        return max(0, min(target_x - SCREEN_WIDTH // 2, LEVEL_WIDTH - SCREEN_WIDTH))

    def spawn_missing_element_stone():
        nonlocal element_stone
        remaining = [(element_id, color) for element_id, color in ELEMENTS if element_id not in active_elements]
        if not remaining:
            element_stone = None
            return
        element_id, color = random.choice(remaining)
        element_stone = ElementStone(element_id, color, UNDERGROUND_ROOM.center)

    def reset_ability_cooldowns():
        for element_id, _ in ELEMENTS:
            ability_cooldowns[element_id] = 0

    def tick_ability_cooldowns():
        for element_id in ability_cooldowns:
            ability_cooldowns[element_id] = max(0, ability_cooldowns[element_id] - 1)

    def ability_ready(element_id):
        return element_id in active_elements and ability_cooldowns[element_id] == 0

    def use_ability(element_id):
        ability_cooldowns[element_id] = ABILITY_COOLDOWN_FRAMES

    def draw_player_at(surface, camera, position, clip_rect=None, force_idle=False):
        saved_rect = player.rect.copy()
        saved_vel_x = player.vel.x
        saved_clip = surface.get_clip()
        if clip_rect:
            surface.set_clip(clip_rect)
        player.rect.topleft = (round(position[0]), round(position[1]))
        if force_idle:
            player.vel.x = 0
        player.draw(surface, camera, player_sprites, ticks, level_complete_timer)
        player.rect = saved_rect
        player.vel.x = saved_vel_x
        if clip_rect:
            surface.set_clip(saved_clip)

    def draw_transition_pipe_cover(target_surface, pipe, camera=0):
        pipe.draw(target_surface, camera)

    def begin_transition(target):
        nonlocal transition_from, transition_target, transition_timer, transition_switched, game_state
        nonlocal transition_surface_camera_x, transition_direction, transition_start_player_x, camera_x
        transition_from = area
        transition_target = target
        transition_timer = 0
        transition_switched = False
        transition_direction = "down" if target == "underground" else "up"
        transition_start_player_x = player.rect.x
        air_gusts.clear()
        rain_clouds.clear()
        fireballs.clear()
        fire_pops.clear()
        if target == "surface":
            transition_surface_camera_x = clamp_surface_camera(surface_exit_pipe.rect.centerx)
            camera_x = transition_surface_camera_x
        else:
            transition_surface_camera_x = camera_x
            spawn_missing_element_stone()
        game_state = "transition"

    def render_area(target_surface, render_area, render_camera_x, draw_active_player=True, player_y_offset=0, draw_overlay=True):
        if render_area == "surface":
            draw_background(target_surface, render_camera_x, scenery, environment_sprites, nature_sprites)
            sink_progress = level_complete_sink_progress()
            draw_tree_of_life_base_tufts(target_surface, goal, render_camera_x, nature_sprites, sink_progress)
            draw_tree_of_life(target_surface, goal, render_camera_x, nature_sprites, sink_progress)
            for platform in platforms:
                draw_platform(target_surface, platform, render_camera_x, scenery, environment_sprites)
            draw_ground_tuft_layer(target_surface, render_camera_x, scenery, nature_sprites)
            draw_foreground_nature(target_surface, render_camera_x, scenery, nature_sprites)
            for pipe in mining_pipes:
                pipe.draw(target_surface, render_camera_x)
            for dead_mushroom in dead_mushrooms:
                dead_mushroom.draw(target_surface, render_camera_x, restoration_sprites)
            for baby_mushroom in baby_mushrooms:
                baby_mushroom.draw(target_surface, render_camera_x, restoration_sprites)
            for spore in spores:
                spore.draw(target_surface, render_camera_x, restoration_sprites)
            for enemy in enemies:
                enemy.draw(target_surface, render_camera_x, enemy_sprites, ticks)
            draw_refinery_goal(target_surface, goal, render_camera_x, environment_sprites, sink_progress)
        else:
            draw_underground_room(target_surface, environment_sprites)
            if element_stone:
                element_stone.draw(target_surface, 0, ticks)
            underground_entry_pipe.draw(target_surface, 0)
            underground_exit_pipe.draw(target_surface, 0)
            for enemy in underground_enemies:
                enemy.draw(target_surface, 0, enemy_sprites, ticks)

        for effect in effects:
            effect.draw(target_surface, render_camera_x if render_area == "surface" else 0)
        ability_camera = render_camera_x if render_area == "surface" else 0
        for fireball in fireballs:
            fireball.draw(target_surface, ability_camera)
        for fire_pop in fire_pops:
            fire_pop.draw(target_surface, ability_camera)
        for rain_cloud in rain_clouds:
            rain_cloud.draw(target_surface, ability_camera, environment_sprites.get("clouds"))
        for air_gust in air_gusts:
            air_gust.draw(target_surface, ability_camera)
        if draw_active_player:
            saved_y = player.rect.y
            player.rect.y += round(player_y_offset)
            player.draw(target_surface, render_camera_x if render_area == "surface" else 0, player_sprites, ticks, level_complete_timer)
            player.rect.y = saved_y
        if draw_overlay:
            draw_hud(target_surface, font, player)
            draw_element_hud(target_surface, active_elements, ability_cooldowns, hud_sprites, ticks)
            for banner in banners:
                banner.draw(target_surface, banner_font)

    def render_stacked_transition(progress):
        top_layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        bottom_layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        render_area(top_layer, "surface", transition_surface_camera_x, False, 0, False)
        render_area(bottom_layer, "underground", 0, False, 0, False)

        if transition_direction == "down":
            center_progress = min(1, progress / 0.22)
            sink = min(1, max(0, (progress - 0.18) / 0.32))
            emerge = max(0, (progress - 0.58) / 0.42)
            if progress < 0.45:
                target_x = surface_entry_pipe.rect.centerx - PLAYER_SIZE[0] // 2
                centered_x = transition_start_player_x + (target_x - transition_start_player_x) * (1 - (1 - center_progress) ** 3)
                draw_player_at(
                    top_layer,
                    transition_surface_camera_x,
                    (
                        centered_x,
                        surface_entry_pipe.rect.top - PLAYER_SIZE[1] + sink * (PLAYER_SIZE[1] + 18),
                    ),
                    None,
                    True,
                )
                draw_transition_pipe_cover(top_layer, surface_entry_pipe, transition_surface_camera_x)
            if emerge > 0:
                draw_player_at(
                    bottom_layer,
                    0,
                    (
                        underground_entry_pipe.rect.centerx - PLAYER_SIZE[0] // 2,
                        underground_entry_pipe.rect.bottom - PLAYER_SIZE[1] + emerge * 46,
                    ),
                    pygame.Rect(0, underground_entry_pipe.rect.bottom, SCREEN_WIDTH, SCREEN_HEIGHT - underground_entry_pipe.rect.bottom),
                    True,
                )
                draw_transition_pipe_cover(bottom_layer, underground_entry_pipe, 0)
            view_y = progress * UNDERGROUND_LAYER_Y
        else:
            suck = min(1, progress / 0.38)
            emerge = max(0, (progress - 0.58) / 0.42)
            if progress < 0.48:
                draw_player_at(
                    bottom_layer,
                    0,
                    (
                        underground_exit_pipe.rect.left - PLAYER_SIZE[0] + suck * (PLAYER_SIZE[0] + 24),
                        UNDERGROUND_ROOM.bottom - PLAYER_SIZE[1],
                    ),
                    None,
                    True,
                )
                draw_transition_pipe_cover(bottom_layer, underground_exit_pipe, 0)
            if emerge > 0:
                draw_player_at(
                    top_layer,
                    transition_surface_camera_x,
                    (
                        surface_exit_pipe.rect.centerx - PLAYER_SIZE[0] // 2,
                        surface_exit_pipe.rect.top - emerge * PLAYER_SIZE[1],
                    ),
                    None,
                    True,
                )
                draw_transition_pipe_cover(top_layer, surface_exit_pipe, transition_surface_camera_x)
            view_y = (1 - progress) * UNDERGROUND_LAYER_Y

        screen.fill((0, 0, 0))
        screen.blit(top_layer, (0, round(-view_y)))
        screen.blit(bottom_layer, (0, round(UNDERGROUND_LAYER_Y - view_y)))
        draw_hud(screen, font, player)
        draw_element_hud(screen, active_elements, ability_cooldowns, hud_sprites, ticks)

    running = True
    while running:
        ticks = pygame.time.get_ticks()
        tick_ability_cooldowns()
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
                        reset_world(player, dead_mushrooms, enemies)
                        reset_enemies(underground_enemies)
                        effects.clear()
                        baby_mushrooms.clear()
                        spores.clear()
                        air_gusts.clear()
                        rain_clouds.clear()
                        fireballs.clear()
                        fire_pops.clear()
                        reset_ability_cooldowns()
                        element_stone = None
                        banners = [Banner("LEVEL START", 110)]
                        level_complete_timer = 0
                        camera_x = 0
                        shake_timer = 0
                        area = "surface"
                        game_state = "play"
                        select_message = None
                elif event.key == pygame.K_r:
                    player.coins = 0
                    player.lives = 3
                    player.finished_laps = 0
                    reset_world(player, dead_mushrooms, enemies)
                    reset_enemies(underground_enemies)
                    effects.clear()
                    baby_mushrooms.clear()
                    spores.clear()
                    air_gusts.clear()
                    rain_clouds.clear()
                    fireballs.clear()
                    fire_pops.clear()
                    active_elements.clear()
                    reset_ability_cooldowns()
                    element_stone = None
                    banners = [Banner("LEVEL START", 110)]
                    level_complete_timer = 0
                    shake_timer = 0
                    area = "surface"
                    camera_x = 0
                elif event.key == pygame.K_DOWN and game_state == "play" and level_complete_timer == 0:
                    if area == "surface" and player_is_on_pipe(player, surface_entry_pipe):
                        begin_transition("underground")
                    elif ability_ready("earth") and player.try_ground_pound(sounds):
                        use_ability("earth")
                        effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (78, 155, 74), 8))
                elif event.key in (pygame.K_RIGHT, pygame.K_d) and game_state == "play" and level_complete_timer == 0 and area == "underground":
                    if player_is_entering_wall_pipe(player, underground_exit_pipe):
                        begin_transition("surface")
                elif event.key in (pygame.K_SPACE, pygame.K_w) and game_state == "play" and level_complete_timer == 0:
                    if ability_ready("air") and player.try_double_jump(sounds):
                        use_ability("air")
                        air_gusts.append(AirGust(player.rect.centerx, player.rect.bottom + 4))
                elif event.key == pygame.K_UP and game_state == "play" and level_complete_timer == 0:
                    if ability_ready("water"):
                        use_ability("water")
                        rain_bottom = GROUND_Y if area == "surface" else UNDERGROUND_ROOM.bottom
                        start_x = player.rect.centerx - player.facing * 26
                        start_y = player.rect.centery - 8
                        target_x = player.rect.centerx
                        target_y = player.rect.top - 208
                        rain_clouds.append(RainCloud(start_x, start_y, target_x, target_y, rain_bottom))
                        sounds.play("spore")
                elif event.key in (pygame.K_LCTRL, pygame.K_RCTRL) and game_state == "play" and level_complete_timer == 0:
                    if ability_ready("fire"):
                        use_ability("fire")
                        fireballs.append(Fireball(player.rect.centerx + player.facing * 26, player.rect.centery, player.facing))
                        sounds.play("enemy")

        if game_state == "select":
            draw_character_select(screen, scenery, hero_sprites, selected_hero, title_font, font, ticks, environment_sprites, nature_sprites, select_message)
            pygame.display.flip()
            clock.tick(FPS)
            continue

        if game_state == "transition":
            transition_timer += 1
            progress = min(1, transition_timer / TRANSITION_FRAMES)
            if not transition_switched and transition_timer >= TRANSITION_FRAMES // 2:
                transition_switched = True
                effects.clear()
                air_gusts.clear()
                rain_clouds.clear()
                fireballs.clear()
                fire_pops.clear()
                player.death_timer = 0
                if transition_target == "underground":
                    reset_enemies(underground_enemies)

            render_stacked_transition(progress)
            pygame.display.flip()
            clock.tick(FPS)
            if transition_timer >= TRANSITION_FRAMES:
                area = transition_target
                if area == "underground":
                    place_player(underground_spawn)
                    player.vel.y = 4
                    camera_x = 0
                else:
                    place_player(surface_return_spawn)
                    camera_x = transition_surface_camera_x
                game_state = "play"
                transition_from = None
                transition_target = None
            continue

        keys = pygame.key.get_pressed()
        if (
            game_state == "play"
            and area == "underground"
            and level_complete_timer == 0
            and (keys[pygame.K_RIGHT] or keys[pygame.K_d])
            and player_is_entering_wall_pipe(player, underground_exit_pipe)
        ):
            begin_transition("surface")
            continue

        active_colliders = surface_colliders if area == "surface" else underground_colliders
        previous_death_timer = player.death_timer
        if level_complete_timer == 0:
            previous_player_rect = player.update(keys, active_colliders, sounds)
        else:
            previous_player_rect = player.rect.copy()

        if previous_death_timer > 0 and player.death_timer == 0:
            game_over = player.finish_death()
            previous_player_rect = player.rect.copy()
            if game_over:
                player.coins = 0
                player.lives = 3
                player.finished_laps = 0
                reset_world(player, dead_mushrooms, enemies)
                reset_enemies(underground_enemies)
                effects.clear()
                baby_mushrooms.clear()
                spores.clear()
                air_gusts.clear()
                rain_clouds.clear()
                fireballs.clear()
                fire_pops.clear()
                active_elements.clear()
                reset_ability_cooldowns()
                element_stone = None
                banners.clear()
                level_complete_timer = 0
                shake_timer = 0
                area = "surface"
                select_message = "GAME OVER"
                game_state = "select"
                continue
            banners.append(Banner("TRY AGAIN", 80))

        if area == "surface":
            for enemy in enemies:
                enemy.update(platforms, mining_pipes)
            handle_enemy_collisions(player, previous_player_rect, enemies, effects, sounds)

            for dead_mushroom in dead_mushrooms:
                if dead_mushroom.can_rejuvenate(player):
                    baby_mushrooms.append(dead_mushroom.rejuvenate())
                    effects.append(BurstEffect(dead_mushroom.rect.centerx, dead_mushroom.rect.centery, (255, 214, 69), 12))
                    sounds.play("spore")
                dead_mushroom.update()

            for baby_mushroom in baby_mushrooms:
                baby_mushroom.update()
                if baby_mushroom.ready_to_release_spores():
                    released_spores = baby_mushroom.release_spores()
                    player.coins += len(released_spores)
                    spores.extend(released_spores)

            for spore in spores:
                spore.update()
            spores = [spore for spore in spores if not spore.done]
        else:
            for enemy in underground_enemies:
                enemy.update(underground_platforms, [underground_exit_pipe], UNDERGROUND_ROOM.left, UNDERGROUND_ROOM.right)
            handle_enemy_collisions(player, previous_player_rect, underground_enemies, effects, sounds)
            if element_stone and element_stone.update(player, active_elements):
                effects.append(BurstEffect(element_stone.rect.centerx, element_stone.rect.centery, element_stone.color, 14))
                sounds.play("spore")

        active_enemies = enemies if area == "surface" else underground_enemies
        for fireball in fireballs:
            fireball.update(active_colliders, active_enemies, effects, fire_pops)
        fireballs = [fireball for fireball in fireballs if not fireball.done]

        for fire_pop in fire_pops:
            fire_pop.update()
        fire_pops = [fire_pop for fire_pop in fire_pops if not fire_pop.done]

        for rain_cloud in rain_clouds:
            rain_cloud.update()
            if area == "surface" and not rain_cloud.done:
                rain_rect = rain_cloud.rain_rect()
                for baby_mushroom in baby_mushrooms:
                    if baby_mushroom.rain_bonus_released or not rain_rect.colliderect(baby_mushroom.rain_trigger_rect()):
                        continue
                    released_spores = baby_mushroom.release_rain_bonus_spores()
                    player.coins += len(released_spores)
                    spores.extend(released_spores)
                    effects.append(BurstEffect(baby_mushroom.pos.x, baby_mushroom.pos.y - BABY_MUSHROOM_SIZE[1] // 2, (175, 232, 246), 10))
        rain_clouds = [rain_cloud for rain_cloud in rain_clouds if not rain_cloud.done]

        for air_gust in air_gusts:
            air_gust.update()
        air_gusts = [air_gust for air_gust in air_gusts if not air_gust.done]

        if area == "surface" and level_complete_timer == 0 and player.rect.colliderect(goal):
            player.finished_laps += 1
            level_complete_timer = LEVEL_COMPLETE_TOTAL_FRAMES
            shake_timer = REFINERY_SINK_FRAMES
            player.vel.x = 0
            banners.append(Banner("LEVEL COMPLETE", 96))
            effects.append(BurstEffect(goal.centerx, goal.y + 48, (255, 108, 81), 14))
            sounds.play("complete")

        if level_complete_timer > 0:
            exit_progress = level_complete_exit_progress()
            if area == "surface" and not player.on_ground:
                previous_player_rect = player.update({pygame.K_RIGHT: False, pygame.K_LEFT: False, pygame.K_d: False, pygame.K_a: False, pygame.K_SPACE: False, pygame.K_w: False}, active_colliders, sounds)
            elif area == "surface" and exit_progress > 0:
                player.vel.x = PLAYER_SPEED
                player.facing = 1
                player.rect.x += round(PLAYER_SPEED)
            elif area == "surface":
                player.vel.x = 0
            level_complete_timer -= 1
            if level_complete_timer == 0:
                reset_world(player, dead_mushrooms, enemies)
                reset_enemies(underground_enemies)
                effects.clear()
                baby_mushrooms.clear()
                spores.clear()
                air_gusts.clear()
                rain_clouds.clear()
                fireballs.clear()
                fire_pops.clear()
                element_stone = None
                banners.clear()
                select_message = "ROUND COMPLETE"
                game_state = "select"
                camera_x = 0
                shake_timer = 0
                area = "surface"
                continue

        if player.pound_impact:
            player.pound_impact = False
            shake_timer = EARTHQUAKE_FRAMES
            sounds.play("enemy")
            effects.append(BurstEffect(player.rect.centerx, player.rect.bottom, (255, 214, 69), 14))
            active_enemies = enemies if area == "surface" else underground_enemies
            for enemy in active_enemies:
                enemy.stun(random.randint(FPS * 2, FPS * 4))

        for effect in effects:
            effect.update()
        effects = [effect for effect in effects if not effect.done]

        for banner in banners:
            banner.update()
        banners = [banner for banner in banners if not banner.done]

        if area == "surface":
            if level_complete_timer > 0:
                target_camera = goal.centerx - SCREEN_WIDTH // 2
            else:
                target_camera = player.rect.centerx - SCREEN_WIDTH // 2
            camera_x += (target_camera - camera_x) * 0.12
            camera_x = max(0, min(camera_x, LEVEL_WIDTH - SCREEN_WIDTH))
        else:
            camera_x = 0
        shake_x = 0
        if shake_timer > 0:
            shake_timer -= 1
            strength = 10 * min(1, shake_timer / EARTHQUAKE_FRAMES)
            shake_x = round(math.sin(shake_timer * 1.9) * strength)

        render_camera_x = camera_x - shake_x
        if area == "surface":
            render_area(screen, area, render_camera_x)
        else:
            if shake_x:
                room_frame = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                render_area(room_frame, area, 0)
                screen.fill((0, 0, 0))
                screen.blit(room_frame, (shake_x, 0))
            else:
                render_area(screen, area, 0)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
