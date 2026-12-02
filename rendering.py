import math

import pygame

from settings import *

STRUCTURE_BLOCK_SCALE_CACHE = {}
SCALED_SURFACE_CACHE = {}
HILL_SURFACE_Y_CACHE = {}


def cached_scaled_surface(sprite, size, alpha=None, smooth=True):
    if not sprite:
        return None
    width, height = size
    if width <= 0 or height <= 0:
        return None
    cache_key = (id(sprite), width, height, alpha, smooth)
    scaled = SCALED_SURFACE_CACHE.get(cache_key)
    if scaled is None:
        transform = pygame.transform.smoothscale if smooth else pygame.transform.scale
        scaled = transform(sprite, (width, height))
        if alpha is not None:
            scaled = scaled.copy()
            scaled.set_alpha(alpha)
        SCALED_SURFACE_CACHE[cache_key] = scaled
    return scaled

def lerp_color(a, b, amount):
    return tuple(round(a[i] + (b[i] - a[i]) * amount) for i in range(3))


def draw_shadow(surface, center_x, bottom_y, width, height):
    shadow_rect = pygame.Rect(0, 0, width, height)
    shadow_rect.center = (center_x, bottom_y + 3)
    shadow_surface = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surface, (*SHADOW, 60), shadow_surface.get_rect())
    surface.blit(shadow_surface, shadow_rect)


def draw_repeating_texture(surface, image, dest_rect, tile_height=None, overlap=0):
    if not image or dest_rect.width <= 0 or dest_rect.height <= 0:
        return
    tile_height = tile_height or dest_rect.height
    tile_width = max(1, round(image.get_width() * tile_height / image.get_height()))
    step_x = max(1, tile_width - overlap)
    tile = cached_scaled_surface(image, (tile_width, tile_height))
    saved_clip = surface.get_clip()
    surface.set_clip(dest_rect.clip(surface.get_rect()))
    first_x = dest_rect.left + math.floor((0 - dest_rect.left) / step_x) * step_x
    first_y = dest_rect.top + math.floor((0 - dest_rect.top) / tile_height) * tile_height
    y = first_y
    while y < dest_rect.bottom:
        x = first_x
        while x < dest_rect.right:
            surface.blit(tile, (x, y))
            x += step_x
        y += tile_height
    surface.set_clip(saved_clip)


def draw_platform(surface, rect, camera_x, scenery, environment_sprites=None):
    draw_rect = rect.move(-camera_x, 0)
    if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
        return

    is_ground = rect.top == GROUND_Y and rect.height >= 100
    if environment_sprites and environment_sprites.get("grass") and environment_sprites.get("dirt"):
        grass = environment_sprites["grass"]
        dirt = environment_sprites["dirt"]
        terrain_overlap = environment_sprites.get("terrain_tile_overlap", 0)
        terrain_surface_raise = environment_sprites.get("terrain_surface_raise", 0)
        terrain_surface_extra_height = environment_sprites.get("terrain_surface_extra_height", 0)
        if is_ground:
            grass_height = min(PLATFORM_ART_HEIGHT, rect.height)
            grass_rect = pygame.Rect(
                draw_rect.x,
                draw_rect.y - terrain_surface_raise,
                draw_rect.width,
                grass_height + terrain_surface_extra_height,
            )
            dirt_top = draw_rect.y + round(30 * (PLATFORM_ART_HEIGHT / 72))
            dirt_rect = pygame.Rect(draw_rect.x, dirt_top, draw_rect.width, draw_rect.bottom - dirt_top)
            draw_repeating_texture(surface, dirt, dirt_rect, 88, terrain_overlap)
            draw_repeating_texture(surface, grass, grass_rect, grass_rect.height, terrain_overlap)
            return

        grass_height = PLATFORM_ART_HEIGHT
        visual_rect = pygame.Rect(
            draw_rect.x,
            draw_rect.y - terrain_surface_raise,
            draw_rect.width,
            grass_height + terrain_surface_extra_height,
        )
        dirt_top = draw_rect.y + round(26 * (PLATFORM_ART_HEIGHT / 72))
        if dirt_top < visual_rect.bottom:
            dirt_rect = pygame.Rect(draw_rect.x, dirt_top, draw_rect.width, visual_rect.bottom - dirt_top)
            draw_repeating_texture(surface, dirt, dirt_rect, 46, terrain_overlap)
        draw_repeating_texture(surface, grass, visual_rect, visual_rect.height, terrain_overlap)
        return

    if is_ground:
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


def draw_ground_gap(surface, gap, camera_x, sprite=None):
    left, right = gap
    rect = pygame.Rect(round(left - camera_x), GROUND_Y, right - left, SCREEN_HEIGHT - GROUND_Y)
    if rect.right < -80 or rect.left > SCREEN_WIDTH + 80:
        return

    if sprite:
        draw_repeating_texture(surface, sprite, rect, 180)
        veil = pygame.Surface(rect.size, pygame.SRCALPHA)
        veil.fill((0, 0, 0, 58))
        surface.blit(veil, rect)
    else:
        pygame.draw.rect(surface, (16, 18, 24), rect)
        pygame.draw.rect(surface, (37, 31, 27), rect.inflate(-12, 0))
    for edge_x, direction in ((rect.left, 1), (rect.right, -1)):
        pygame.draw.rect(surface, DIRT, (edge_x - 5 if direction < 0 else edge_x, rect.top, 5, rect.height))
        pygame.draw.line(surface, (86, 54, 38), (edge_x, rect.top), (edge_x, rect.bottom), 2)
    lip = pygame.Rect(rect.left - 8, rect.top, rect.width + 16, 8)
    pygame.draw.rect(surface, (74, 48, 36), lip, border_radius=2)
    pygame.draw.line(surface, (33, 30, 28), lip.bottomleft, lip.bottomright, 2)


def draw_structure_block(surface, rect, camera_x, sprite=None):
    draw_rect = rect.move(-camera_x, 0)
    if draw_rect.right < -80 or draw_rect.left > SCREEN_WIDTH + 80:
        return

    if sprite:
        block = cached_scaled_surface(sprite, draw_rect.size)
        surface.blit(block, draw_rect)
        return

    pygame.draw.rect(surface, STRUCTURE_BLOCK_DARK, draw_rect, border_radius=3)
    face = draw_rect.inflate(-5, -5)
    pygame.draw.rect(surface, STRUCTURE_BLOCK, face, border_radius=2)

    top_face = pygame.Rect(face.x, face.y, face.width, max(8, face.height // 4))
    left_edge = pygame.Rect(face.x, face.y, max(6, face.width // 6), face.height)
    bottom_edge = pygame.Rect(face.x, face.bottom - max(6, face.height // 6), face.width, max(6, face.height // 6))
    pygame.draw.rect(surface, STRUCTURE_BLOCK_LIGHT, top_face, border_radius=2)
    pygame.draw.rect(surface, (203, 112, 76), left_edge, border_radius=2)
    pygame.draw.rect(surface, (132, 62, 50), bottom_edge, border_radius=2)

    bevel_points = [
        (draw_rect.left + 4, draw_rect.top + 4),
        (draw_rect.right - 5, draw_rect.top + 4),
        (draw_rect.right - 10, draw_rect.top + 10),
        (draw_rect.left + 9, draw_rect.top + 10),
    ]
    pygame.draw.polygon(surface, (248, 174, 112), bevel_points)
    pygame.draw.line(surface, (92, 43, 39), draw_rect.bottomleft, draw_rect.bottomright, 3)
    pygame.draw.line(surface, (92, 43, 39), draw_rect.topright, draw_rect.bottomright, 2)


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
    hill = cached_scaled_surface(sprite, (target_width, target_height))
    rect = hill.get_rect()
    rect.centerx = round(center_x)
    rect.bottom = round(bottom_y)
    surface.blit(hill, rect)


def hill_surface_y(sprite, center_x, bottom_y, radius, speed, world_x):
    rect = hill_sprite_rect(sprite, center_x, bottom_y, radius, speed)
    local_x = max(0, min(rect.width - 1, round(world_x - rect.left)))
    target_width, target_height = rect.size
    cache_key = (id(sprite), target_width, target_height, local_x)
    cached_y = HILL_SURFACE_Y_CACHE.get(cache_key)
    if cached_y is not None:
        return rect.top + cached_y
    scaled = cached_scaled_surface(sprite, (target_width, target_height))
    for local_y in range(target_height):
        if scaled.get_at((local_x, local_y)).a > 18:
            HILL_SURFACE_Y_CACHE[cache_key] = local_y + 3
            return rect.top + local_y + 3
    HILL_SURFACE_Y_CACHE[cache_key] = rect.height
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
    scaled = cached_scaled_surface(sprite, (width, height), alpha)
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
            bottom_y = hill_surface_y(hill_sprite, hill_draw_x, hill_bottom_y(base_y, radius, speed), radius, speed, tree_x) + tree.get("sink", BACKGROUND_TREE_HILL_SINK)
            draw_scaled_sprite(surface, sprite, tree_x, bottom_y, tree["scale"], 210)
        else:
            draw_x = (tree["x"] - camera_x * tree["speed"]) % (LEVEL_WIDTH + 600) - 300
            draw_scaled_sprite(surface, sprite, draw_x, tree["bottom"], tree["scale"], 210)


def draw_foreground_nature(surface, camera_x, scenery, nature_sprites=None):
    if not nature_sprites:
        return
    foreground_scale = nature_sprites.get("foreground_scale", 1)
    for item in scenery.get("foreground_nature", []):
        sprites = nature_sprites.get(item["group"], [])
        if not sprites:
            continue
        sprite = sprites[item["index"] % len(sprites)]
        draw_x = item["x"] - camera_x
        if draw_x < -420 or draw_x > SCREEN_WIDTH + 420:
            continue
        draw_scaled_sprite(surface, sprite, draw_x, item["bottom"], item["scale"] * foreground_scale)


def draw_ground_tuft_layer(surface, camera_x, scenery, nature_sprites=None):
    if not nature_sprites or not nature_sprites.get("grass"):
        return
    if nature_sprites.get("hide_ground_tufts"):
        return
    grass_sprites = nature_sprites["grass"]
    tuft_scale_modifier = nature_sprites.get("ground_tuft_scale", 1)
    for tuft in scenery.get("ground_tufts", []):
        draw_x = tuft["x"] - camera_x
        if draw_x < -120 or draw_x > SCREEN_WIDTH + 120:
            continue
        sprite = grass_sprites[tuft["index"] % len(grass_sprites)]
        draw_scaled_sprite(surface, sprite, draw_x, tuft["bottom"], tuft["scale"] * tuft_scale_modifier)


def draw_tree_of_life(surface, goal, camera_x, nature_sprites=None, emerge_progress=0):
    sprite = nature_sprites.get("tree_of_life") if nature_sprites else None
    if not sprite or emerge_progress <= 0:
        return
    height = goal.height
    scale = height / sprite.get_height()
    width = round(sprite.get_width() * scale)
    tree = cached_scaled_surface(sprite, (width, height))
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
        scaled = cached_scaled_surface(sprite, (width, height), alpha)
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
        sprite = cached_scaled_surface(refinery, (width, height))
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


def draw_hud(surface, font, player, level=None):
    level_name = f"   {level['name']}" if level else ""
    label = f"Spores: {player.coins}   Lives: {player.lives}   Restored: {player.finished_laps}{level_name}"
    text = font.render(label, True, TEXT)
    surface.blit(text, (20, 16))


def draw_debug_overlay(surface, font, clock, controllers=None, audio_info=None):
    controller_label = "controller: none"
    if controllers:
        names = [controller.get_name() for controller in controllers]
        controller_label = f"controller: {', '.join(names)}"

    lines = (
        f"FPS {clock.get_fps():5.1f} / target {FPS}",
        f"frame {clock.get_time():3d} ms   raw {clock.get_rawtime():3d} ms",
        f"display: {pygame.display.get_driver()}",
        controller_label,
    )
    if audio_info:
        lines = lines + (audio_info,)
    rendered_lines = [font.render(line, True, (238, 250, 255)) for line in lines]
    width = max(line.get_width() for line in rendered_lines) + 22
    height = len(rendered_lines) * 24 + 14
    panel = pygame.Surface((width, height), pygame.SRCALPHA)
    panel.fill((8, 13, 18, 188))
    pygame.draw.rect(panel, (96, 208, 224, 180), panel.get_rect(), 1, border_radius=5)
    surface.blit(panel, (18, SCREEN_HEIGHT - height - 18))
    for index, line in enumerate(rendered_lines):
        surface.blit(line, (29, SCREEN_HEIGHT - height - 10 + index * 24))


def draw_liquid_fill(surface, rect, color, fill_ratio, ticks):
    if fill_ratio <= 0:
        return
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    center = (rect.width // 2, round(rect.height * 0.51))
    radius = round(rect.width * 0.35)
    max_liquid_height = radius * 2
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


def recharge_fill_ratio(current_charges, max_charges, recharge_timer):
    if max_charges <= 0:
        return 0
    if current_charges >= max_charges:
        return 1
    base = current_charges / max_charges
    if recharge_timer <= 0:
        return base
    partial = 1 - recharge_timer / ABILITY_COOLDOWN_FRAMES
    return max(0, min(1, base + partial / max_charges))


def draw_element_hud(surface, element_current_charges, element_max_charges, element_recharge_timers=None, hud_sprites=None, ticks=0):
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
        tier_frames = {1: "bronze", 2: "silver", 3: "gold"}
        for index, (element_id, color) in enumerate(ELEMENTS):
            current_charges = element_current_charges.get(element_id, 0)
            max_charges = element_max_charges.get(element_id, 0)
            recharge_timer = (element_recharge_timers or {}).get(element_id, 0)
            frame_name = tier_frames.get(max_charges, "disabled")
            frame = frame_cache[frame_name]
            rect = frame.get_rect(topleft=(start_x + index * (orb_width + gap), top))
            if max_charges > 0:
                fill_ratio = recharge_fill_ratio(current_charges, max_charges, recharge_timer) * max_charges / MAX_ELEMENT_CHARGES
                draw_liquid_fill(surface, rect, color, fill_ratio, ticks)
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
        current_charges = element_current_charges.get(element_id, 0)
        max_charges = element_max_charges.get(element_id, 0)
        recharge_timer = (element_recharge_timers or {}).get(element_id, 0)
        if max_charges > 0:
            diameter = radius * 2
            fill_layer = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
            pygame.draw.circle(fill_layer, color, (radius, radius), radius)
            fill_ratio = recharge_fill_ratio(current_charges, max_charges, recharge_timer) * max_charges / MAX_ELEMENT_CHARGES
            visible_height = max(1, round(diameter * fill_ratio))
            source_rect = pygame.Rect(0, diameter - visible_height, diameter, visible_height)
            surface.blit(fill_layer, (center[0] - radius, center[1] + radius - visible_height), source_rect)
        rim_color = (82, 70, 62)
        if max_charges == 1:
            rim_color = (184, 122, 60)
        elif max_charges == 2:
            rim_color = (190, 198, 206)
        elif max_charges >= 3:
            rim_color = (255, 212, 82)
        pygame.draw.circle(surface, rim_color, center, radius, 3)


def wrap_text(text, font, max_width):
    lines = []
    current = ""
    for word in text.split():
        candidate = word if not current else f"{current} {word}"
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_ability_tip(surface, element_id, color, title_font, font, ticks):
    tip = ELEMENT_TIPS.get(element_id)
    if not tip:
        return

    dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    dim.fill((8, 10, 18, 138))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(0, 0, 560, 270)
    panel.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    glow = pygame.Surface((panel.width + 70, panel.height + 70), pygame.SRCALPHA)
    pygame.draw.rect(glow, (*color, 46), glow.get_rect(), border_radius=18)
    surface.blit(glow, (panel.x - 35, panel.y - 35))

    pygame.draw.rect(surface, (255, 248, 210), panel, border_radius=8)
    pygame.draw.rect(surface, BANNER_EDGE, panel, 5, border_radius=8)
    inner = panel.inflate(-22, -22)
    pygame.draw.rect(surface, (*color, 44), inner, 2, border_radius=6)

    orb_center = (panel.centerx, panel.top + 56)
    pulse = 1 + math.sin(ticks * 0.01) * 0.08
    orb_radius = round(24 * pulse)
    pygame.draw.circle(surface, (*color, 70), orb_center, orb_radius + 16)
    pygame.draw.circle(surface, color, orb_center, orb_radius)
    pygame.draw.circle(surface, (255, 232, 128), orb_center, orb_radius, 3)
    pygame.draw.circle(surface, (255, 255, 245), (orb_center[0] - 7, orb_center[1] - 8), 7)

    title_surface = title_font.render(tip["title"].upper(), True, TEXT)
    title_rect = title_surface.get_rect(center=(panel.centerx, panel.top + 111))
    surface.blit(title_surface, title_rect)

    y = panel.top + 148
    for line in wrap_text(tip["body"], font, panel.width - 96):
        text_surface = font.render(line, True, TEXT)
        surface.blit(text_surface, text_surface.get_rect(center=(panel.centerx, y)))
        y += 31


def draw_title_logo(surface, ui_sprites=None, center_y=145, max_width=760, max_height=285, alpha=255, offset_x=0):
    logo = ui_sprites.get("logo") if ui_sprites else None
    if not logo:
        title = pygame.font.Font(None, 78).render(STORY_TITLE, True, TEXT)
        title.set_alpha(alpha)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2 + offset_x, center_y)))
        return

    scale = min(max_width / logo.get_width(), max_height / logo.get_height())
    width = round(logo.get_width() * scale)
    height = round(logo.get_height() * scale)
    scaled = cached_scaled_surface(logo, (width, height), alpha if alpha < 255 else None)
    surface.blit(scaled, scaled.get_rect(center=(SCREEN_WIDTH // 2 + offset_x, center_y)))


def draw_menu_items(surface, font, items, selected_index, center_y):
    gap = 54
    start_y = center_y - (len(items) - 1) * gap // 2
    for index, label in enumerate(items):
        selected = index == selected_index
        color = (255, 248, 210) if selected else (229, 238, 214)
        text = font.render(label.upper(), True, color)
        rect = text.get_rect(center=(SCREEN_WIDTH // 2, start_y + index * gap))
        if selected:
            glow_rect = rect.inflate(86, 20)
            glow = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 190, 78, 76), glow.get_rect(), border_radius=6)
            surface.blit(glow, glow_rect)
            left = font.render("<", True, (255, 213, 90))
            right = font.render(">", True, (255, 213, 90))
            surface.blit(left, left.get_rect(midright=(rect.left - 18, rect.centery)))
            surface.blit(right, right.get_rect(midleft=(rect.right + 18, rect.centery)))
        surface.blit(text, rect)


def draw_overlay_menu(surface, title_font, font, items, selected_index):
    dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    dim.fill((7, 10, 14, 148))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(0, 0, 430, 300)
    panel.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    glow = pygame.Surface((panel.width + 70, panel.height + 70), pygame.SRCALPHA)
    pygame.draw.rect(glow, (255, 190, 78, 50), glow.get_rect(), border_radius=18)
    surface.blit(glow, (panel.x - 35, panel.y - 35))
    pygame.draw.rect(surface, (20, 34, 33), panel, border_radius=8)
    pygame.draw.rect(surface, (255, 213, 90), panel, 3, border_radius=8)
    pygame.draw.rect(surface, (95, 181, 157), panel.inflate(-18, -18), 1, border_radius=6)

    title = title_font.render("MENU", True, (255, 248, 210))
    surface.blit(title, title.get_rect(center=(panel.centerx, panel.top + 60)))
    draw_menu_items(surface, font, items, selected_index, panel.centery + 48)


def draw_story_card(
    surface,
    scenery,
    title_font,
    font,
    environment_sprites=None,
    nature_sprites=None,
    ui_sprites=None,
    story_panel_index=0,
    title_screen_mode="story",
    title_menu_index=0,
    options_menu_index=0,
    invincible=False,
    starting_magic_level=MAX_ELEMENT_CHARGES,
    debug_overlay_enabled=False,
    sound_enabled=True,
):
    draw_background(surface, 0, scenery, environment_sprites, nature_sprites)
    ground_preview = pygame.Rect(0, GROUND_Y, LEVEL_WIDTH, SCREEN_HEIGHT - GROUND_Y)
    draw_platform(surface, ground_preview, 0, scenery, environment_sprites)

    dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    dim.fill((18, 24, 24, 72))
    surface.blit(dim, (0, 0))

    draw_title_logo(surface, ui_sprites)

    if title_screen_mode in ("story", "menu"):
        draw_menu_items(surface, title_font, ("Start", "Options"), title_menu_index, 475)
        return

    if title_screen_mode == "options":
        option_label = "Invincible: On" if invincible else "Invincible: Off"
        magic_label = f"Starting Magic Level: {starting_magic_level}"
        debug_label = "Debug Overlay: On" if debug_overlay_enabled else "Debug Overlay: Off"
        sound_label = "Sound: On" if sound_enabled else "Sound: Off"
        draw_menu_items(surface, font, (option_label, magic_label, debug_label, sound_label, "Back"), options_menu_index, 475)
        return

    draw_menu_items(surface, title_font, ("Start", "Options"), title_menu_index, 475)


def draw_centered_text(surface, font, label, center, color, alpha=255):
    text = font.render(label, True, color)
    if alpha < 255:
        text.set_alpha(alpha)
    surface.blit(text, text.get_rect(center=center))


def draw_world_start(surface, scenery, hero_sprite, hero, level, world, title_font, font, ticks, environment_sprites=None, nature_sprites=None, message=None, invincible=False, available_levels=None, selected_level_index=0, completed_count=0, ui_sprites=None, transition_progress=0):
    draw_background(surface, 0, scenery, environment_sprites, nature_sprites)
    ground_preview = pygame.Rect(0, GROUND_Y, LEVEL_WIDTH, SCREEN_HEIGHT - GROUND_Y)
    draw_platform(surface, ground_preview, 0, scenery, environment_sprites)
    draw_ground_tuft_layer(surface, 0, scenery, nature_sprites)
    draw_foreground_nature(surface, 0, scenery, nature_sprites)

    progress = max(0, min(1, transition_progress))
    fade_alpha = round(255 * (1 - progress))
    slide_y = round(-190 * progress)
    slide_x = round(-SCREEN_WIDTH * progress)
    draw_title_logo(surface, ui_sprites, center_y=128 + slide_y, max_width=620, max_height=235, alpha=fade_alpha)

    if message:
        draw_centered_text(surface, font, message, (SCREEN_WIDTH // 2, 250 + slide_y), BANNER_EDGE, fade_alpha)

    sprite = hero_sprite.get("idle", 1) if hero_sprite else None
    if sprite:
        bob = round(math.sin(ticks / 220) * 5)
        hero_size = 230
        preview = cached_scaled_surface(sprite, (hero_size, hero_size), round(255 * (1 - progress * 0.45)))
        surface.blit(preview, preview.get_rect(midbottom=(SCREEN_WIDTH // 2, GROUND_Y + 9 + bob + round(80 * progress))))

    title_label = f"{world['element'].upper()} LEVEL {level['stage']}"
    draw_centered_text(surface, title_font, title_label, (SCREEN_WIDTH // 2 + slide_x, 352), (255, 248, 210), fade_alpha)
    draw_centered_text(surface, font, f"{world['name']}  |  {hero['name']}", (SCREEN_WIDTH // 2 + slide_x, 397), (229, 238, 214), fade_alpha)

    level_count = len(available_levels or [])
    if level_count > 1:
        left = title_font.render("<", True, (255, 213, 90))
        right = title_font.render(">", True, (255, 213, 90))
        left.set_alpha(fade_alpha)
        right.set_alpha(fade_alpha)
        surface.blit(left, left.get_rect(center=(SCREEN_WIDTH // 2 - 245 + slide_x, 375)))
        surface.blit(right, right.get_rect(center=(SCREEN_WIDTH // 2 + 245 + slide_x, 375)))
        draw_centered_text(surface, font, f"{selected_level_index + 1} / {level_count}", (SCREEN_WIDTH // 2 + slide_x, 438), (229, 238, 214), fade_alpha)
