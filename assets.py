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
            self.big_frames[name] = scale_to_sprite_canvas(frame, PLAYER_BIG_SPRITE_SIZE)
            self.small_frames[name] = scale_to_sprite_canvas(frame, PLAYER_SMALL_SPRITE_SIZE)
            self.frames[name] = self.big_frames[name]
        self.add_blend_frames()

    def get(self, name, facing, size="big"):
        source = self.small_frames if size == "small" else self.big_frames
        image = source.get(name)
        if image and facing < 0:
            return pygame.transform.flip(image, True, False)
        return image

    def add_blend_frames(self):
        blend_pairs = {
            "run_1_idle_blend": ("run_1", "idle"),
            "idle_run_2_blend": ("idle", "run_2"),
            "run_2_idle_blend": ("run_2", "idle"),
            "idle_run_1_blend": ("idle", "run_1"),
        }
        for name, (first, second) in blend_pairs.items():
            self.big_frames[name] = blend_frames(self.big_frames[first], self.big_frames[second])
            self.small_frames[name] = blend_frames(self.small_frames[first], self.small_frames[second])
            self.frames[name] = self.big_frames[name]


def scale_to_sprite_canvas(frame, canvas_size):
    width, height = frame.get_size()
    if width <= 0 or height <= 0:
        return pygame.Surface((canvas_size, canvas_size), pygame.SRCALPHA)

    scale = min(canvas_size / width, canvas_size / height)
    scaled_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    scaled = pygame.transform.smoothscale(frame, scaled_size)
    canvas = pygame.Surface((canvas_size, canvas_size), pygame.SRCALPHA)
    rect = scaled.get_rect()
    rect.centerx = canvas_size // 2
    rect.bottom = canvas_size
    canvas.blit(scaled, rect)
    return canvas


def blend_frames(first, second, first_alpha=255, second_alpha=128):
    result = pygame.Surface(first.get_size(), pygame.SRCALPHA)
    first_layer = first.copy()
    second_layer = second.copy()
    first_layer.set_alpha(first_alpha)
    second_layer.set_alpha(second_alpha)
    result.blit(first_layer, (0, 0))
    result.blit(second_layer, (0, 0))
    return result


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


def load_environment_sprites(theme="earth"):
    theme_dir = ENVIRONMENT_SPRITE_DIR if theme == "earth" else ENVIRONMENT_SPRITE_DIR / theme

    def themed_path(filename):
        themed = theme_dir / filename
        if themed.exists():
            return themed
        return ENVIRONMENT_SPRITE_DIR / filename

    grass_filename = "grass_tile.png"
    dirt_filename = "dirt_tile.png"
    if theme != "earth":
        if (theme_dir / "grass_strip.png").exists():
            grass_filename = "grass_strip.png"
        if (theme_dir / "dirt_strip.png").exists():
            dirt_filename = "dirt_strip.png"
    structure_block_filename = "blocks/structure_block.png"
    if theme == "water" and (theme_dir / "blocks/coral_brick.png").exists():
        structure_block_filename = "blocks/coral_brick.png"

    sprite_specs = {
        "refinery": "oil_refinery_goal.png",
        "grass": grass_filename,
        "dirt": dirt_filename,
        "structure_block": structure_block_filename,
        "gap_wall": "gaps/cave_gap_wall.png",
    }
    sprites = {"clouds": [], "hills": []}
    if theme in ("water", "air", "fire"):
        sprites["terrain_tile_overlap"] = 12
    if theme == "air":
        sprites["terrain_surface_raise"] = 8
        sprites["terrain_surface_extra_height"] = 8
    if theme == "fire":
        sprites["terrain_surface_raise"] = 6
        sprites["terrain_surface_extra_height"] = 6
    if theme == "water":
        sprites["terrain_surface_raise"] = 18
        sprites["terrain_surface_extra_height"] = 18
    for name, filename in sprite_specs.items():
        sprite_path = themed_path(filename)
        if sprite_path.exists():
            image = pygame.image.load(str(sprite_path)).convert_alpha()
            sprites[name] = trim_alpha(image) if name in ("refinery", "structure_block") else image
    for index in range(1, 7):
        sprite_path = themed_path(f"clouds/cloud_{index:02}.png")
        if sprite_path.exists():
            sprites["clouds"].append(trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha()))
    for index in range(1, 7):
        sprite_path = themed_path(f"hills/hill_{index:02}.png")
        if sprite_path.exists():
            sprites["hills"].append(trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha()))
    return sprites


def load_nature_sprites(theme="earth"):
    theme_dir = NATURE_SPRITE_DIR if theme == "earth" else NATURE_SPRITE_DIR / theme

    def themed_path(filename):
        themed = theme_dir / filename
        if themed.exists():
            return themed
        return NATURE_SPRITE_DIR / filename

    sprites = {"grass": [], "bushes": [], "trees": [], "tree_of_life": None}
    if theme in ("water", "air", "fire"):
        sprites["hide_ground_tufts"] = True
    if theme == "air":
        sprites["foreground_scale"] = 0.78
    if theme == "fire":
        sprites["foreground_scale"] = 0.58
    groups = {
        "grass": "grass_tuft_",
        "bushes": "bush_",
        "trees": "tree_bg_",
    }
    for group, prefix in groups.items():
        for index in range(1, 6):
            sprite_path = themed_path(f"{prefix}{index:02}.png")
            if sprite_path.exists():
                sprites[group].append(trim_alpha(pygame.image.load(str(sprite_path)).convert_alpha()))
    tree_path = themed_path("tree_of_life.png")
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


def load_ui_sprites():
    sprite_specs = {
        "logo": "lumentera_logo_transparent.png",
    }
    sprites = {}
    for name, filename in sprite_specs.items():
        sprite_path = UI_SPRITE_DIR / filename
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
