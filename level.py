import random

import pygame

from settings import *
from entities import DeadMushroom, Enemy, MiningPipe, CeilingPipe, WallPipe, BurstEffect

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
        if any(left - 80 <= x <= right + 80 for left, right in GROUND_GAPS):
            continue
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
    occupied_ranges = [
        (700, 930),
        (1590, 1795),
        (2460, 2690),
        (2780, 2990),
        (3540, 3825),
        (3840, 4145),
        (4135, 4370),
        (5200, 5520),
        (5395, 5620),
        (6680, 7005),
        (7380, 8140),
        (8500, 9120),
    ]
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
            tree_index = rng.randrange(5)
            scale = rng.uniform(0.42, 1.02) * (0.86 if speed > 0.2 else 1)
            center_bias = max(0.34, 0.62 - scale * 0.26)
            if tree_index in (1, 3):
                center_bias *= 0.72
            sink = BACKGROUND_TREE_HILL_SINK + round(scale * 7)
            if tree_index in (1, 3):
                sink += 22
            offset = rng.randint(-round(radius * center_bias), round(radius * center_bias))
            background_trees.append(
                {
                    "hill_index": index,
                    "offset": offset,
                    "speed": speed,
                    "index": tree_index,
                    "scale": scale,
                    "sink": sink,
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


def make_level():
    platforms = make_ground_segments() + [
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
    structure_blocks = (
        make_block_pyramid(2580, GROUND_Y, 3)
        + make_block_pyramid(5360, GROUND_Y, 5)
        + make_gap_pyramid(GROUND_GAPS[-1], GROUND_Y, 5)
        + make_one_sided_block_pyramid(7540, GROUND_Y, 10)
    )
    platforms.extend(structure_blocks)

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

    goal = pygame.Rect(8900, GROUND_Y - 360, 270, 360)
    return platforms, structure_blocks, dead_mushrooms, enemies, mining_pipes, goal


def make_ground_segments():
    segments = []
    current_x = 0
    for gap_left, gap_right in sorted(GROUND_GAPS):
        if gap_left > current_x:
            segments.append(pygame.Rect(current_x, GROUND_Y, gap_left - current_x, 110))
        current_x = max(current_x, gap_right)
    if current_x < LEVEL_WIDTH:
        segments.append(pygame.Rect(current_x, GROUND_Y, LEVEL_WIDTH - current_x, 110))
    return segments


def make_block_pyramid(center_x, ground_y, layers):
    blocks = []
    width = STRUCTURE_BLOCK_WIDTH
    height = STRUCTURE_BLOCK_HEIGHT
    for row in range(layers):
        count = layers - row
        row_width = count * width
        row_left = center_x - row_width / 2
        top = ground_y - (row + 1) * height
        for column in range(count):
            blocks.append(pygame.Rect(round(row_left + column * width), top, width, height))
    return blocks


def make_one_sided_block_pyramid(left_x, ground_y, layers):
    blocks = []
    width = STRUCTURE_BLOCK_WIDTH
    height = STRUCTURE_BLOCK_HEIGHT
    right_x = left_x + layers * width
    for row in range(layers):
        count = layers - row
        row_left = right_x - count * width
        top = ground_y - (row + 1) * height
        for column in range(count):
            blocks.append(pygame.Rect(row_left + column * width, top, width, height))
    return blocks


def make_gap_pyramid(gap, ground_y, layers):
    gap_left, gap_right = gap
    blocks = []
    width = STRUCTURE_BLOCK_WIDTH
    height = STRUCTURE_BLOCK_HEIGHT
    left_start = gap_left - layers * width
    for column in range(layers):
        height_count = column + 1
        x = left_start + column * width
        for row in range(height_count):
            blocks.append(pygame.Rect(x, ground_y - (row + 1) * height, width, height))
    for column in range(layers):
        height_count = layers - column
        x = gap_right + column * width
        for row in range(height_count):
            blocks.append(pygame.Rect(x, ground_y - (row + 1) * height, width, height))
    return blocks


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


def handle_enemy_collisions(player, previous_player_rect, enemies, effects, sounds, element_max_charges=None, element_current_charges=None, element_recharge_timers=None, invincible=False):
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
        elif invincible:
            player.invincible_timer = max(player.invincible_timer, FPS // 2)
            player.vel.x = -player.facing * 2.5
            player.vel.y = min(player.vel.y, -4)
            effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (175, 232, 246), 6))
            sounds.play("spore")
        else:
            damage_result = player.hurt(element_max_charges, element_current_charges, element_recharge_timers)
            if isinstance(damage_result, tuple) and damage_result[0] == "element_lost":
                lost_element = damage_result[1]
                effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (255, 108, 81), 10))
                sounds.play("enemy")
                return lost_element
            elif damage_result == "dead":
                effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (255, 108, 81), 10))
                sounds.play("death")
                return "dead"
    return None
