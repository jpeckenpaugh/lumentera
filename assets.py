import pygame

from settings import *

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
        "structure_block": "blocks/structure_block.png",
        "gap_wall": "gaps/cave_gap_wall.png",
    }
    sprites = {"clouds": [], "hills": []}
    for name, filename in sprite_specs.items():
        sprite_path = ENVIRONMENT_SPRITE_DIR / filename
        if sprite_path.exists():
            image = pygame.image.load(str(sprite_path)).convert_alpha()
            sprites[name] = trim_alpha(image) if name in ("refinery", "structure_block") else image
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


def load_effect_sprites():
    sprite_specs = {
        "tornado": "tornado_whirlwind.png",
    }
    sprites = {}
    for name, filename in sprite_specs.items():
        sprite_path = EFFECT_SPRITE_DIR / filename
        if sprite_path.exists():
            sprites[name] = trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha())
    return sprites
