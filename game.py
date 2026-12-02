import asyncio
import math
import random

import pygame

from assets import (
    PlayerSprites,
    load_enemy_sprites,
    load_environment_sprites,
    load_effect_sprites,
    load_hud_sprites,
    load_nature_sprites,
    load_restoration_sprites,
    load_ui_sprites,
)
from entities import *
from level import *
from rendering import *
from settings import *
from sound import SoundBank


class ControllerInput:
    def __init__(self, keys, controller):
        self.keys = keys
        self.controller = controller

    def __getitem__(self, key):
        if self.keys[key]:
            return True
        if self.controller is None:
            return False

        axis_x = self.controller.get_axis(0) if self.controller.get_numaxes() > 0 else 0
        hat_x = 0
        if self.controller.get_numhats() > 0:
            hat_x, _ = self.controller.get_hat(0)

        if key in (pygame.K_LEFT, pygame.K_a):
            return axis_x < -CONTROLLER_AXIS_DEADZONE or hat_x < 0
        if key in (pygame.K_RIGHT, pygame.K_d):
            return axis_x > CONTROLLER_AXIS_DEADZONE or hat_x > 0
        if key == pygame.K_SPACE:
            return (
                self.controller.get_numbuttons() > CONTROLLER_A_BUTTON
                and self.controller.get_button(CONTROLLER_A_BUTTON)
            )
        return False


def connected_controller(controllers):
    return controllers[0] if controllers else None


def add_controller(controllers, device_index):
    controller = pygame.joystick.Joystick(device_index)
    controller.init()
    controller_id = controller.get_instance_id()
    if any(existing.get_instance_id() == controller_id for existing in controllers):
        return controller
    controllers.append(controller)
    return controller


def refresh_controllers():
    controllers = []
    for device_index in range(pygame.joystick.get_count()):
        add_controller(controllers, device_index)
    return controllers


def key_action(key):
    if key == pygame.K_ESCAPE:
        return "menu"
    if key == DEBUG_UNLOCK_KEY:
        return "debug_unlock"
    if key == INVINCIBLE_TOGGLE_KEY:
        return "toggle_invincible"
    if key == SOUND_TOGGLE_KEY:
        return "toggle_sound"
    if key in (pygame.K_RETURN, pygame.K_SPACE):
        return "confirm"
    if key in (pygame.K_LEFT, pygame.K_a):
        return "left"
    if key in (pygame.K_RIGHT, pygame.K_d):
        return "right"
    if key == pygame.K_r:
        return "reset"
    if key == pygame.K_DOWN:
        return "down"
    if key == pygame.K_UP:
        return "up"
    if key in (pygame.K_LCTRL, pygame.K_RCTRL):
        return "fire"
    return None


def controller_button_action(button):
    if button == CONTROLLER_START_BUTTON:
        return "menu"
    if button == CONTROLLER_BACK_BUTTON:
        return "reset"
    if button == CONTROLLER_A_BUTTON:
        return "confirm"
    if button in (CONTROLLER_B_BUTTON, CONTROLLER_X_BUTTON):
        return "fire"
    if button == CONTROLLER_Y_BUTTON:
        return "up"
    return None


def controller_hat_action(value):
    hat_x, hat_y = value
    if hat_y < 0:
        return "down"
    if hat_y > 0:
        return "up"
    if hat_x < 0:
        return "left"
    if hat_x > 0:
        return "right"
    return None


async def main():
    try:
        pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 256)
        pygame.init()
        pygame.mixer.init()
    except pygame.error:
        pygame.init()
    pygame.joystick.init()
    pygame.display.set_caption("Shape Scroller")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 34)
    banner_font = pygame.font.Font(None, 58)
    title_font = pygame.font.Font(None, 66)
    sounds = SoundBank()
    hero_sprites = {hero_id: PlayerSprites(hero) for hero_id, hero in HEROES.items()}
    enemy_sprites = load_enemy_sprites()
    restoration_sprites = load_restoration_sprites()
    environment_sprite_sets = {world_id: load_environment_sprites(world_id) for world_id in ELEMENT_ORDER}
    effect_sprites = load_effect_sprites()
    nature_sprite_sets = {world_id: load_nature_sprites(world_id) for world_id in ELEMENT_ORDER}
    hud_sprites = load_hud_sprites()
    ui_sprites = load_ui_sprites()
    controllers = refresh_controllers()
    game_state = "story"
    select_message = None
    invincible_mode = False
    debug_overlay_enabled = False
    story_panel_index = 0
    story_panel_timer = 0
    title_menu_index = 0
    options_menu_index = 0
    starting_magic_level = MAX_ELEMENT_CHARGES
    title_screen_mode = "menu"
    start_transition_timer = 0
    overlay_menu_open = False
    overlay_menu_index = 0
    completed_level_ids = set()
    selected_level_index = 0
    current_level = next(level for level in LEVEL_DEFINITIONS if level["id"] == CURRENT_LEVEL_ID)
    current_world = WORLD_DEFINITIONS[current_level["world"]]
    current_hero = HEROES[current_level["hero_id"]]
    player_sprites = hero_sprites[current_hero["id"]]
    environment_sprites = environment_sprite_sets[current_level["world"]]
    nature_sprites = nature_sprite_sets[current_level["world"]]

    platforms, structure_blocks, dead_mushrooms, enemies, mining_pipes, goal = make_level()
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
    pending_water_casts = []
    pending_fire_casts = []
    fireballs = []
    fire_pops = []
    active_elements = set()
    element_max_charges = {element_id: 0 for element_id, _ in ELEMENTS}
    element_current_charges = {element_id: 0 for element_id, _ in ELEMENTS}
    element_recharge_timers = {element_id: 0 for element_id, _ in ELEMENTS}
    gained_elements_this_round = set()
    element_stone = None
    surface_element_stone = None
    ability_tip = None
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
        player.can_glide = False
        player.flap_timer = 0
        player.double_jump_available = True

    def clamp_surface_camera(target_x):
        return max(0, min(target_x - SCREEN_WIDTH // 2, LEVEL_WIDTH - SCREEN_WIDTH))

    def available_level_choices():
        for stage in range(1, LEVEL_TIER_COUNT + 1):
            choices = [
                level
                for level in LEVEL_DEFINITIONS
                if level["stage"] == stage and level["id"] not in completed_level_ids
            ]
            if choices:
                return choices
        return []

    def set_current_level(level):
        nonlocal current_level, current_world, current_hero, player_sprites, environment_sprites, nature_sprites
        current_level = level
        current_world = WORLD_DEFINITIONS[current_level["world"]]
        current_hero = HEROES[current_level["hero_id"]]
        player_sprites = hero_sprites[current_hero["id"]]
        environment_sprites = environment_sprite_sets[current_level["world"]]
        nature_sprites = nature_sprite_sets[current_level["world"]]

    def sync_selected_level():
        nonlocal selected_level_index
        choices = available_level_choices()
        if not choices:
            return []
        selected_level_index %= len(choices)
        set_current_level(choices[selected_level_index])
        return choices

    def current_level_start_banner():
        return f"{current_world['element'].upper()} {current_level['stage']} BEGINS"

    def prepare_selected_level():
        nonlocal player_sprites, element_stone, ability_tip, banners, level_complete_timer, camera_x, shake_timer, area, select_message
        sync_selected_level()
        player_sprites = hero_sprites[current_hero["id"]]
        player.coins = 0
        player.lives = 3
        reset_world(player, dead_mushrooms, enemies)
        reset_enemies(underground_enemies)
        effects.clear()
        baby_mushrooms.clear()
        spores.clear()
        air_gusts.clear()
        rain_clouds.clear()
        pending_water_casts.clear()
        pending_fire_casts.clear()
        fireballs.clear()
        fire_pops.clear()
        gained_elements_this_round.clear()
        set_starting_element_charges()
        sync_player_size_to_elements()
        element_stone = None
        place_current_level_stone()
        ability_tip = None
        banners = [Banner(current_level_start_banner(), 110)]
        level_complete_timer = 0
        camera_x = 0
        shake_timer = 0
        area = "surface"
        select_message = None

    def restart_run():
        nonlocal element_stone, ability_tip, banners, level_complete_timer, camera_x, shake_timer, area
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
        pending_water_casts.clear()
        pending_fire_casts.clear()
        fireballs.clear()
        fire_pops.clear()
        set_starting_element_charges()
        sync_player_size_to_elements()
        element_stone = None
        place_current_level_stone()
        ability_tip = None
        banners = [Banner(current_level_start_banner(), 110)]
        level_complete_timer = 0
        shake_timer = 0
        area = "surface"
        camera_x = 0

    def overlay_menu_items():
        if game_state == "play":
            return ("Restart", "Quit", "Cancel")
        return ("Restart", "Exit", "Cancel")

    def activate_overlay_menu():
        nonlocal running, overlay_menu_open, overlay_menu_index, game_state, title_screen_mode
        item = overlay_menu_items()[overlay_menu_index]
        if item == "Restart":
            overlay_menu_open = False
            overlay_menu_index = 0
            if game_state == "play":
                restart_run()
            else:
                title_screen_mode = "menu"
                game_state = "story"
        elif item in ("Quit", "Exit"):
            running = False
        else:
            overlay_menu_open = False
            overlay_menu_index = 0

    def spawn_missing_element_stone():
        nonlocal element_stone
        element_stone = None

    def place_current_level_stone():
        nonlocal surface_element_stone
        element_id = current_level["element"]
        target_rank = current_level["element_rank"]
        if element_max_charges[element_id] >= target_rank:
            surface_element_stone = None
            return
        color = next(color for current_id, color in ELEMENTS if current_id == element_id)
        surface_element_stone = ElementStone(element_id, color, (390, GROUND_Y - 66))

    def refresh_active_elements():
        active_elements.clear()
        active_elements.update(element_id for element_id, charges in element_max_charges.items() if charges > 0)

    def ability_ready(element_id):
        return element_current_charges[element_id] > 0

    def use_ability(element_id):
        if element_current_charges[element_id] <= 0:
            return False
        element_current_charges[element_id] -= 1
        if element_current_charges[element_id] < element_max_charges[element_id] and element_recharge_timers[element_id] <= 0:
            element_recharge_timers[element_id] = ABILITY_COOLDOWN_FRAMES
        refresh_active_elements()
        sync_player_size_to_elements()
        return True

    def clear_element_charges():
        for element_id in element_max_charges:
            element_max_charges[element_id] = 0
            element_current_charges[element_id] = 0
            element_recharge_timers[element_id] = 0
        gained_elements_this_round.clear()
        refresh_active_elements()

    def set_starting_element_charges():
        for element_id in element_max_charges:
            element_max_charges[element_id] = starting_magic_level
        refill_element_charges()
        gained_elements_this_round.clear()
        refresh_active_elements()
        sync_player_size_to_elements()

    def refill_element_charges():
        for element_id in element_max_charges:
            element_current_charges[element_id] = element_max_charges[element_id]
            element_recharge_timers[element_id] = 0

    def max_element_charges():
        for element_id in element_max_charges:
            element_max_charges[element_id] = MAX_ELEMENT_CHARGES
        refill_element_charges()
        refresh_active_elements()
        sync_player_size_to_elements()

    def sync_player_size_to_elements():
        player.set_size_state(any(charges > 0 for charges in element_max_charges.values()))

    def gain_element_charge(element_id):
        was_powerless = not any(charges > 0 for charges in element_max_charges.values())
        element_max_charges[element_id] = min(MAX_ELEMENT_CHARGES, element_max_charges[element_id] + 1)
        element_current_charges[element_id] = element_max_charges[element_id]
        element_recharge_timers[element_id] = 0
        gained_elements_this_round.add(element_id)
        refresh_active_elements()
        if was_powerless and element_max_charges[element_id] > 0:
            player.grow_big()

    def tick_element_recharges():
        for element_id in element_recharge_timers:
            if element_max_charges[element_id] <= 0 or element_current_charges[element_id] >= element_max_charges[element_id]:
                element_recharge_timers[element_id] = 0
                continue
            if element_recharge_timers[element_id] <= 0:
                element_recharge_timers[element_id] = ABILITY_COOLDOWN_FRAMES
            element_recharge_timers[element_id] -= 1
            if element_recharge_timers[element_id] <= 0:
                element_current_charges[element_id] = min(element_max_charges[element_id], element_current_charges[element_id] + 1)
                if element_current_charges[element_id] < element_max_charges[element_id]:
                    element_recharge_timers[element_id] = ABILITY_COOLDOWN_FRAMES

    def show_ability_tip(element_id):
        nonlocal ability_tip, game_state
        tip_color = next((color for current_id, color in ELEMENTS if current_id == element_id), (255, 232, 128))
        ability_tip = (element_id, tip_color)
        player.vel.update(0, 0)
        game_state = "ability_tip"

    def element_name(element_id):
        return element_id.upper()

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
        pending_water_casts.clear()
        pending_fire_casts.clear()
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
            for gap in GROUND_GAPS:
                draw_ground_gap(target_surface, gap, render_camera_x, environment_sprites.get("gap_wall"))
            for platform in platforms:
                if platform not in structure_blocks:
                    draw_platform(target_surface, platform, render_camera_x, scenery, environment_sprites)
            draw_ground_tuft_layer(target_surface, render_camera_x, scenery, nature_sprites)
            draw_foreground_nature(target_surface, render_camera_x, scenery, nature_sprites)
            for block in structure_blocks:
                draw_structure_block(target_surface, block, render_camera_x, environment_sprites.get("structure_block"))
            for pipe in mining_pipes:
                pipe.draw(target_surface, render_camera_x)
            if surface_element_stone:
                surface_element_stone.draw(target_surface, render_camera_x, ticks)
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
            air_gust.draw(target_surface, ability_camera, effect_sprites)
        if draw_active_player:
            saved_y = player.rect.y
            player.rect.y += round(player_y_offset)
            if player.glide_timer > 0:
                whirl_phase = player.glide_timer * 0.24
                whirl_x = math.sin(whirl_phase) * 12
                whirl_y = math.cos(whirl_phase * 1.15) * 16 + math.sin(whirl_phase * 0.58) * 7
                whirl_scale = 2.48 * (1 + math.sin(whirl_phase * 1.65) * 0.14)
                whirl_alpha = 0.42 + math.cos(whirl_phase * 1.65) * 0.08
                draw_wind_tornado(
                    target_surface,
                    render_camera_x if render_area == "surface" else 0,
                    player.rect.centerx + whirl_x,
                    player.rect.bottom - 116 + whirl_y,
                    effect_sprites,
                    whirl_scale,
                    whirl_alpha,
                )
            player.draw(target_surface, render_camera_x if render_area == "surface" else 0, player_sprites, ticks, level_complete_timer)
            player.rect.y = saved_y
        if draw_overlay:
            draw_hud(target_surface, font, player, current_level)
            draw_element_hud(target_surface, element_current_charges, element_max_charges, element_recharge_timers, hud_sprites, ticks)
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
        draw_hud(screen, font, player, current_level)
        draw_element_hud(screen, element_current_charges, element_max_charges, element_recharge_timers, hud_sprites, ticks)

    def present_frame():
        if debug_overlay_enabled:
            draw_debug_overlay(screen, font, clock, controllers, sounds.debug_info())
        if overlay_menu_open:
            draw_overlay_menu(screen, title_font, font, overlay_menu_items(), overlay_menu_index)
        pygame.display.flip()
        clock.tick(FPS)

    running = True
    while running:
        # Yield to the browser event loop on every outer iteration. This is
        # reached before the frame body and before any `continue`, so the
        # title, story, select, transition, and gameplay frames all yield.
        await asyncio.sleep(0)
        ticks = pygame.time.get_ticks()
        if game_state == "play" and level_complete_timer == 0 and not overlay_menu_open:
            tick_element_recharges()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.JOYDEVICEADDED:
                add_controller(controllers, event.device_index)
            elif event.type == pygame.JOYDEVICEREMOVED:
                controllers = refresh_controllers()
            elif event.type in (pygame.KEYDOWN, pygame.JOYBUTTONDOWN, pygame.JOYHATMOTION):
                if event.type == pygame.KEYDOWN:
                    action = key_action(event.key)
                elif event.type == pygame.JOYBUTTONDOWN:
                    action = controller_button_action(event.button)
                else:
                    action = controller_hat_action(event.value)

                if overlay_menu_open:
                    if action == "up":
                        overlay_menu_index = (overlay_menu_index - 1) % len(overlay_menu_items())
                    elif action == "down":
                        overlay_menu_index = (overlay_menu_index + 1) % len(overlay_menu_items())
                    elif action == "confirm":
                        activate_overlay_menu()
                    elif action in ("menu", "fire", "reset"):
                        overlay_menu_open = False
                        overlay_menu_index = 0
                    continue

                if action == "quit":
                    running = False
                elif action == "menu":
                    overlay_menu_open = True
                    overlay_menu_index = 0
                elif action == "debug_unlock":
                    debug_overlay_enabled = True
                    max_element_charges()
                    element_stone = None
                    surface_element_stone = None
                    sounds.play("spore")
                    if game_state in ("story", "select"):
                        select_message = "DEBUG: ALL ELEMENTS UNLOCKED"
                    else:
                        banners.append(Banner("DEBUG: ALL ELEMENTS", 80))
                elif action == "toggle_invincible" and game_state in ("story", "select"):
                    invincible_mode = not invincible_mode
                    select_message = "INVINCIBLE ON" if invincible_mode else "INVINCIBLE OFF"
                elif action == "toggle_sound":
                    sounds.toggle_muted()
                    message = "SOUND OFF" if sounds.muted else "SOUND ON"
                    if game_state in ("story", "select"):
                        select_message = message
                    else:
                        banners.append(Banner(message, 60))
                    if not sounds.muted:
                        sounds.play("spore")
                elif game_state == "ability_tip":
                    if action == "confirm":
                        ability_tip = None
                        game_state = "play"
                elif game_state == "story":
                    if title_screen_mode == "menu":
                        if action in ("up", "down", "left", "right"):
                            title_menu_index = 1 - title_menu_index
                        elif action == "confirm":
                            if title_menu_index == 0:
                                sync_selected_level()
                                game_state = "select"
                            else:
                                title_screen_mode = "options"
                    elif title_screen_mode == "options":
                        if action == "up":
                            options_menu_index = (options_menu_index - 1) % 5
                        elif action == "down":
                            options_menu_index = (options_menu_index + 1) % 5
                        elif action in ("left", "right", "confirm"):
                            if options_menu_index == 0:
                                invincible_mode = not invincible_mode
                            elif options_menu_index == 1:
                                offset = -1 if action == "left" else 1
                                starting_magic_level = (starting_magic_level + offset) % (MAX_ELEMENT_CHARGES + 1)
                            elif options_menu_index == 2:
                                debug_overlay_enabled = not debug_overlay_enabled
                            elif options_menu_index == 3:
                                sounds.toggle_muted()
                                if not sounds.muted:
                                    sounds.play("spore")
                            elif options_menu_index == 4 and action == "confirm":
                                title_screen_mode = "menu"
                        elif action in ("fire", "reset"):
                            title_screen_mode = "menu"
                    elif action == "confirm":
                        sync_selected_level()
                        game_state = "select"
                elif game_state == "select":
                    if action == "left":
                        choices = available_level_choices()
                        if choices:
                            selected_level_index = (selected_level_index - 1) % len(choices)
                            sync_selected_level()
                            select_message = None
                    elif action == "right":
                        choices = available_level_choices()
                        if choices:
                            selected_level_index = (selected_level_index + 1) % len(choices)
                            sync_selected_level()
                            select_message = None
                    elif action == "confirm":
                        prepare_selected_level()
                        start_transition_timer = 0
                        game_state = "start_transition"
                elif action == "reset":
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
                    pending_water_casts.clear()
                    pending_fire_casts.clear()
                    fireballs.clear()
                    fire_pops.clear()
                    set_starting_element_charges()
                    sync_player_size_to_elements()
                    element_stone = None
                    place_current_level_stone()
                    ability_tip = None
                    banners = [Banner(current_level_start_banner(), 110)]
                    level_complete_timer = 0
                    shake_timer = 0
                    area = "surface"
                    camera_x = 0
                elif action == "down" and game_state == "play" and level_complete_timer == 0:
                    if area == "surface" and player_is_on_pipe(player, surface_entry_pipe):
                        begin_transition("underground")
                    elif ability_ready("earth") and player.try_ground_pound(sounds):
                        use_ability("earth")
                        effects.append(BurstEffect(player.rect.centerx, player.rect.centery, (78, 155, 74), 8))
                elif action == "right" and game_state == "play" and level_complete_timer == 0 and area == "underground":
                    if player_is_entering_wall_pipe(player, underground_exit_pipe):
                        begin_transition("surface")
                elif action == "confirm" and game_state == "play" and level_complete_timer == 0:
                    if player.on_ground:
                        player.request_jump()
                    elif ability_ready("air") and player.try_double_jump(sounds):
                        use_ability("air")
                        air_gusts.append(AirGust(player.rect.centerx, player.rect.bottom + 4))
                elif action == "up" and game_state == "play" and level_complete_timer == 0:
                    if ability_ready("water") and use_ability("water"):
                        player.cast_spell()
                        pending_water_casts.append({
                            "timer": WATER_SPELL_RELEASE_FRAMES + 1,
                            "level": element_max_charges["water"],
                        })
                elif action == "fire" and game_state == "play" and level_complete_timer == 0:
                    if ability_ready("fire") and use_ability("fire"):
                        player.cast_spell()
                        pending_fire_casts.append({
                            "timer": WATER_SPELL_RELEASE_FRAMES + 1,
                            "level": element_max_charges["fire"],
                        })

        if game_state == "story":
            draw_story_card(
                screen,
                scenery,
                title_font,
                font,
                environment_sprites,
                nature_sprites,
                ui_sprites,
                story_panel_index,
                title_screen_mode,
                title_menu_index,
                options_menu_index,
                invincible_mode,
                starting_magic_level,
                debug_overlay_enabled,
                not sounds.muted,
            )
            present_frame()
            continue

        if game_state == "select":
            choices = sync_selected_level()
            draw_world_start(
                screen,
                scenery,
                player_sprites,
                current_hero,
                current_level,
                current_world,
                title_font,
                font,
                ticks,
                environment_sprites,
                nature_sprites,
                select_message,
                invincible_mode,
                choices,
                selected_level_index,
                len(completed_level_ids),
                ui_sprites,
                0,
            )
            present_frame()
            continue

        if game_state == "start_transition":
            if overlay_menu_open:
                choices = sync_selected_level()
                draw_world_start(
                    screen,
                    scenery,
                    player_sprites,
                    current_hero,
                    current_level,
                    current_world,
                    title_font,
                    font,
                    ticks,
                    environment_sprites,
                    nature_sprites,
                    None,
                    invincible_mode,
                    choices,
                    selected_level_index,
                    len(completed_level_ids),
                    ui_sprites,
                    min(1, start_transition_timer / 36),
                )
                present_frame()
                continue
            start_transition_timer += 1
            progress = min(1, start_transition_timer / 36)
            choices = sync_selected_level()
            draw_world_start(
                screen,
                scenery,
                player_sprites,
                current_hero,
                current_level,
                current_world,
                title_font,
                font,
                ticks,
                environment_sprites,
                nature_sprites,
                None,
                invincible_mode,
                choices,
                selected_level_index,
                len(completed_level_ids),
                ui_sprites,
                progress,
            )
            present_frame()
            if progress >= 1:
                game_state = "play"
            continue

        if game_state == "transition":
            if overlay_menu_open:
                render_stacked_transition(min(1, transition_timer / TRANSITION_FRAMES))
                present_frame()
                continue
            transition_timer += 1
            progress = min(1, transition_timer / TRANSITION_FRAMES)
            if not transition_switched and transition_timer >= TRANSITION_FRAMES // 2:
                transition_switched = True
                effects.clear()
                air_gusts.clear()
                rain_clouds.clear()
                pending_water_casts.clear()
                pending_fire_casts.clear()
                fireballs.clear()
                fire_pops.clear()
                player.death_timer = 0
                if transition_target == "underground":
                    reset_enemies(underground_enemies)

            render_stacked_transition(progress)
            present_frame()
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

        if game_state == "ability_tip":
            if area == "surface":
                render_area(screen, area, camera_x)
            else:
                render_area(screen, area, 0)
            if ability_tip:
                draw_ability_tip(screen, ability_tip[0], ability_tip[1], title_font, font, ticks)
            present_frame()
            continue

        if overlay_menu_open:
            if area == "surface":
                render_area(screen, area, camera_x)
            else:
                render_area(screen, area, 0)
            present_frame()
            continue

        keys = ControllerInput(pygame.key.get_pressed(), connected_controller(controllers))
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
            previous_player_rect = player.update(keys, active_colliders, sounds, invincible_mode)
        else:
            previous_player_rect = player.rect.copy()

        if previous_death_timer > 0 and player.death_timer == 0:
            game_over = player.finish_death()
            previous_player_rect = player.rect.copy()
            clear_element_charges()
            place_current_level_stone()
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
                pending_water_casts.clear()
                pending_fire_casts.clear()
                fireballs.clear()
                fire_pops.clear()
                gained_elements_this_round.clear()
                refresh_active_elements()
                element_stone = None
                surface_element_stone = None
                ability_tip = None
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
            lost_element = handle_enemy_collisions(player, previous_player_rect, enemies, effects, sounds, element_max_charges, element_current_charges, element_recharge_timers, invincible_mode)
            if lost_element and lost_element != "dead":
                refresh_active_elements()
                sync_player_size_to_elements()
                banners.append(Banner(f"{element_name(lost_element)} LOST", 80))

            if surface_element_stone and surface_element_stone.update(player):
                collected_element = surface_element_stone.element_id
                gain_element_charge(collected_element)
                effects.append(BurstEffect(surface_element_stone.rect.centerx, surface_element_stone.rect.centery, surface_element_stone.color, 14))
                sounds.play("spore")
                surface_element_stone = None
                show_ability_tip(collected_element)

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
            lost_element = handle_enemy_collisions(player, previous_player_rect, underground_enemies, effects, sounds, element_max_charges, element_current_charges, element_recharge_timers, invincible_mode)
            if lost_element and lost_element != "dead":
                refresh_active_elements()
                sync_player_size_to_elements()
                banners.append(Banner(f"{element_name(lost_element)} LOST", 80))
            if element_stone and element_stone.update(player):
                collected_element = element_stone.element_id
                gain_element_charge(collected_element)
                effects.append(BurstEffect(element_stone.rect.centerx, element_stone.rect.centery, element_stone.color, 14))
                sounds.play("spore")
                show_ability_tip(collected_element)

        active_enemies = enemies if area == "surface" else underground_enemies
        for fireball in fireballs:
            fireball.update(active_colliders, active_enemies, effects, fire_pops)
        fireballs = [fireball for fireball in fireballs if not fireball.done]

        for fire_pop in fire_pops:
            fire_pop.update()
        fire_pops = [fire_pop for fire_pop in fire_pops if not fire_pop.done]

        for pending_cast in pending_water_casts:
            pending_cast["timer"] -= 1
        ready_water_casts = [pending_cast for pending_cast in pending_water_casts if pending_cast["timer"] <= 0]
        pending_water_casts = [pending_cast for pending_cast in pending_water_casts if pending_cast["timer"] > 0]
        for pending_cast in ready_water_casts:
            rain_bottom = GROUND_Y if area == "surface" else UNDERGROUND_ROOM.bottom
            start_x = player.rect.centerx - player.facing * 26
            start_y = player.rect.centery - 8
            target_x = player.rect.centerx
            target_y = player.rect.top - 208
            rain_clouds.append(RainCloud(start_x, start_y, target_x, target_y, rain_bottom, pending_cast["level"]))
            sounds.play("spore")

        for pending_cast in pending_fire_casts:
            pending_cast["timer"] -= 1
        ready_fire_casts = [pending_cast for pending_cast in pending_fire_casts if pending_cast["timer"] <= 0]
        pending_fire_casts = [pending_cast for pending_cast in pending_fire_casts if pending_cast["timer"] > 0]
        for pending_cast in ready_fire_casts:
            fireballs.append(Fireball(*player.projectile_origin(), player.facing, pending_cast["level"]))
            sounds.play("enemy")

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
            banners.append(Banner("BALANCE RESTORED", 96))
            effects.append(BurstEffect(goal.centerx, goal.y + 48, (255, 108, 81), 14))
            sounds.play("complete")

        if level_complete_timer > 0:
            exit_progress = level_complete_exit_progress()
            if area == "surface" and not player.on_ground:
                previous_player_rect = player.update({pygame.K_RIGHT: False, pygame.K_LEFT: False, pygame.K_d: False, pygame.K_a: False, pygame.K_SPACE: False, pygame.K_z: False}, active_colliders, sounds, invincible_mode)
            elif area == "surface" and exit_progress > 0:
                player.vel.x = PLAYER_SPEED
                player.facing = 1
                player.rect.x += round(PLAYER_SPEED)
            elif area == "surface":
                player.vel.x = 0
            level_complete_timer -= 1
            if level_complete_timer == 0:
                completed_level_ids.add(current_level["id"])
                completed_level_name = f"{current_world['element'].upper()} LEVEL {current_level['stage']}"
                reset_world(player, dead_mushrooms, enemies)
                refill_element_charges()
                sync_player_size_to_elements()
                reset_enemies(underground_enemies)
                effects.clear()
                baby_mushrooms.clear()
                spores.clear()
                air_gusts.clear()
                rain_clouds.clear()
                pending_water_casts.clear()
                pending_fire_casts.clear()
                fireballs.clear()
                fire_pops.clear()
                element_stone = None
                surface_element_stone = None
                ability_tip = None
                banners.clear()
                choices = sync_selected_level()
                if choices:
                    select_message = f"{completed_level_name} RESTORED"
                else:
                    select_message = "ALL BALANCES RESTORED"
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

        present_frame()

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
