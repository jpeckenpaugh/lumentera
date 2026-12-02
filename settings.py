from pathlib import Path

import pygame


SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

LEVEL_WIDTH = 9400
GROUND_Y = 610
GROUND_GAPS = (
    (3620, 3745),
    (3920, 4065),
    (6760, 6925),
)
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
PLAYER_ANIMATION_CROSSFADE_FRAMES = 3
PLAYER_INVINCIBLE_FRAMES = FPS * 2
PLAYER_SHRINK_FRAMES = 36
DOUBLE_JUMP_POSE_FRAMES = 16
AIR_GLIDE_GRAVITY = 0.18
AIR_GLIDE_MAX_FALL_SPEED = 4.2
AIR_GLIDE_MIN_FALL_SPEED = 1.0
MUSHROOM_POUND_SPEED = 22
EARTHQUAKE_FRAMES = 32
DOUBLE_JUMP_SPEED = -16.5
RAIN_CLOUD_FRAMES = 180
RAIN_CLOUD_LEVEL_EXTRA_FRAMES = 36
RAIN_CLOUD_RISE_FRAMES = 44
RAIN_CLOUD_WIDTH = 224
RAIN_AREA_WIDTH = 168
WATER_SPELL_RELEASE_FRAMES = 5
CAST_SPELL_FRAMES = 24
FIREBALL_SPEED = 9.0
FIREBALL_SIZE = 18
FIREBALL_ENEMY_HITBOX_PADDING_X = 10
FIREBALL_ENEMY_HITBOX_PADDING_Y = 8
FIREBALL_ENEMY_HITBOX_TOP_BONUS = 18
ABILITY_COOLDOWN_FRAMES = FPS * 5
ABILITY_DRAIN_FRAMES = 12
PLAYER_SPEED = 5.0
PLAYER_MAX_RUN_SPEED = 10.0
PLAYER_RUN_ACCEL_INTERVAL_FRAMES = FPS // 2
PLAYER_RUN_ACCEL_AMOUNT = 0.5
RUN_CHARGE_LEVEL_1_SPEED = 7.5
RUN_CHARGE_LEVEL_2_SPEED = 10.0
JUMP_SPEED = -18.75
RUN_CHARGE_LEVEL_1_JUMP_MULTIPLIER = 2 ** 0.5
RUN_CHARGE_LEVEL_2_JUMP_MULTIPLIER = 3 ** 0.5
GRAVITY = 0.75
MAX_FALL_SPEED = 18
PLATFORM_ART_HEIGHT = 36
STRUCTURE_BLOCK_WIDTH = 58
STRUCTURE_BLOCK_HEIGHT = 42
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
    ("earth", (66, 176, 84)),
    ("water", (58, 130, 232)),
    ("air", (175, 232, 246)),
    ("fire", (226, 64, 48)),
]
ELEMENT_ORDER = ("earth", "water", "air", "fire")
ELEMENT_STONE_SIZE = 34
MAX_ELEMENT_CHARGES = 3
DEBUG_UNLOCK_KEY = pygame.K_F9
INVINCIBLE_TOGGLE_KEY = pygame.K_i
SOUND_TOGGLE_KEY = pygame.K_m
CONTROLLER_AXIS_DEADZONE = 0.35
CONTROLLER_A_BUTTON = 0
CONTROLLER_B_BUTTON = 1
CONTROLLER_X_BUTTON = 2
CONTROLLER_Y_BUTTON = 3
CONTROLLER_BACK_BUTTON = 6
CONTROLLER_START_BUTTON = 7
STORY_PANEL_FRAMES = FPS * 4
STORY_TITLE = "LUMENTERA: RECLAIM THE LIGHT"
STORY_LINES = (
    "Prince Pomelo was sworn beneath the Rootstar Tree to guard the old balance.",
    "Instead, he sold the deep rights to MarrowWorks: oil, gold, silver, and sacred Lume.",
    "Their pipes bit into the soil, their engines dimmed the hills, and the little folk withered first.",
    "One small creature now follows the ancient elements to restore what the crown abandoned.",
)
WORLD_DEFINITIONS = {
    "earth": {
        "name": "Earth Kingdom",
        "hero_id": "tree",
        "native_form": "Tree Sapling",
        "creatures": "saplings, roots, and soil keepers",
        "theme": "nature consuming, recycling, roots, soil memory, and reclaiming extraction scars",
        "element": "earth",
    },
    "water": {
        "name": "Water Kingdom",
        "hero_id": "mushroom",
        "native_form": "Magic Mushroom",
        "creatures": "magic mushrooms and moon-tide creatures",
        "theme": "rain, cleansing, reflection, and poisoned wetlands",
        "element": "water",
    },
    "air": {
        "name": "Air Kingdom",
        "hero_id": "turtle",
        "native_form": "Winged Turtle",
        "creatures": "winged turtles and bird-turtle kin",
        "theme": "mobility, change, breath, migration, and smoke-clearing wind",
        "element": "air",
    },
    "fire": {
        "name": "Fire Kingdom",
        "hero_id": "wolf",
        "native_form": "Golden Wolf Pup",
        "creatures": "golden wolf pups and ember mammals",
        "theme": "power, lightning, courage, purification, and controlled destruction",
        "element": "fire",
    },
}
LEVEL_DEFINITIONS = []
for world_id in ELEMENT_ORDER:
    world = WORLD_DEFINITIONS[world_id]
    for stage in range(1, 4):
        LEVEL_DEFINITIONS.append(
            {
                "id": f"{world_id}-{stage}",
                "world": world_id,
                "stage": stage,
                "name": f"{world['name']} {stage}",
                "element": world["element"],
                "element_rank": stage,
                "hero_id": world["hero_id"],
                "status": "prototype" if world_id == "earth" and stage == 1 else "placeholder",
            }
        )
CURRENT_LEVEL_ID = "earth-1"
LEVEL_TIER_COUNT = 3
ELEMENT_TIPS = {
    "fire": {
        "title": "Fire Granted",
        "body": "Press Ctrl to launch a fireball. Higher Fire levels pass through more enemies.",
    },
    "earth": {
        "title": "Earth Granted",
        "body": "Press Down while away from pipes to slam the ground and stun nearby enemies.",
    },
    "water": {
        "title": "Water Granted",
        "body": "Press Up to summon a rain cloud. Rain can revive and grow mushrooms.",
    },
    "air": {
        "title": "Air Granted",
        "body": "Press Space in midair to air jump. Hold Space after the burst to glide.",
    },
}

SKY_TOP = (86, 164, 224)
SKY_BOTTOM = (184, 229, 242)
GROUND = (70, 190, 92)
DIRT = (130, 88, 50)
PLATFORM = (180, 88, 56)
PLATFORM_DARK = (139, 63, 48)
PLATFORM_LIGHT = (220, 125, 76)
STRUCTURE_BLOCK = (177, 91, 66)
STRUCTURE_BLOCK_DARK = (113, 54, 46)
STRUCTURE_BLOCK_LIGHT = (234, 151, 98)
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
EFFECT_SPRITE_DIR = BASE_DIR / "assets/sprites/effects"
UI_SPRITE_DIR = BASE_DIR / "assets/sprites/ui"
HEROES = {
    "tree": {
        "id": "tree",
        "name": "Tree Sapling",
        "frame_dir": BASE_DIR / "assets/sprites/tree_hero_frames",
        "animation_dir": BASE_DIR / "assets/sprites/tree_hero_3d_frames",
        "animation_alpha_normalize": True,
        "animation_big_sprite_size": 160,
        "animation_small_sprite_size": 120,
        "animation_bottom_align_clips": ("jump",),
        "animation_per_frame_scale_clips": ("jump",),
        "animation_playback_rates": {
            "cast": 2.0,
        },
        "animation_clip_frame_indices": {
            "jump": (
                0, 1, 2, 3, 4,
                13, 14, 15, 16, 17, 18, 19, 20,
                30, 31, 32, 33, 34, 35, 36, 37,
                38, 39, 40, 41, 42, 43, 44, 45, 46, 47,
                48, 49, 50, 51, 52, 53, 54, 55, 56, 57,
            ),
        },
        "animation_target_height_ratio": 0.92,
        "jump_frame": "4_jump.png",
    },
    "mushroom": {
        "id": "mushroom",
        "name": "Magic Mushroom",
        "frame_dir": BASE_DIR / "assets/sprites/mushroom_hero_modern_frames",
        "animation_dir": BASE_DIR / "assets/sprites/mushroom_hero_3d_frames",
        "animation_alpha_normalize": True,
        "animation_big_sprite_size": 160,
        "animation_small_sprite_size": 120,
        "animation_bottom_align_clips": ("jump",),
        "animation_per_frame_scale_clips": ("jump",),
        "animation_playback_rates": {
            "cast": 2.0,
        },
        "animation_target_height_ratio": 0.92,
        "jump_frame": "4_jump.png",
    },
    "turtle": {
        "id": "turtle",
        "name": "Winged Turtle",
        "frame_dir": BASE_DIR / "assets/sprites/winged_turtle_modern_frames",
        "jump_frame": "4_jump_flap.png",
    },
    "wolf": {
        "id": "wolf",
        "name": "Golden Wolf Pup",
        "frame_dir": BASE_DIR / "assets/sprites/wolf_hero_frames",
        "jump_frame": "4_jump.png",
    },
}
