import math
import random

import pygame

from settings import *
from rendering import draw_shadow

class Player:
    def __init__(self, x, y):
        self.spawn = pygame.Vector2(x, y)
        self.rect = pygame.Rect(x, y, *PLAYER_SIZE)
        self.vel = pygame.Vector2(0, 0)
        self.on_ground = False
        self.coins = 0
        self.lives = 3
        self.is_big = False
        self.health = 1
        self.finished_laps = 0
        self.death_timer = 0
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.size_animation_from = PLAYER_SMALL_SPRITE_SIZE / PLAYER_BIG_SPRITE_SIZE
        self.size_animation_to = PLAYER_SMALL_SPRITE_SIZE / PLAYER_BIG_SPRITE_SIZE
        self.pending_full_reset = False
        self.facing = 1
        self.glide_timer = 0
        self.can_glide = False
        self.flap_timer = 0
        self.double_jump_available = True
        self.ground_pounding = False
        self.pound_impact = False
        self.run_start_timer = 0
        self.run_direction = 0
        self.jump_requested = False
        self.animation_name = None
        self.animation_started_ticks = 0
        self.previous_animation_name = None
        self.previous_animation_started_ticks = 0
        self.previous_animation_loop = True
        self.animation_transition_frames = 0
        self.cast_timer = 0

    def reset_health(self):
        self.is_big = False
        self.health = 1
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.size_animation_from = PLAYER_SMALL_SPRITE_SIZE / PLAYER_BIG_SPRITE_SIZE
        self.size_animation_to = PLAYER_SMALL_SPRITE_SIZE / PLAYER_BIG_SPRITE_SIZE
        self.glide_timer = 0
        self.can_glide = False
        self.flap_timer = 0
        self.double_jump_available = True
        self.ground_pounding = False
        self.pound_impact = False
        self.run_start_timer = 0
        self.run_direction = 0
        self.jump_requested = False
        self.animation_name = None
        self.animation_started_ticks = 0
        self.previous_animation_name = None
        self.previous_animation_started_ticks = 0
        self.previous_animation_loop = True
        self.animation_transition_frames = 0
        self.cast_timer = 0

    def target_visual_scale(self):
        return 1 if self.is_big else PLAYER_SMALL_SPRITE_SIZE / PLAYER_BIG_SPRITE_SIZE

    def animate_size_to(self, is_big):
        if self.is_big == is_big and self.shrink_timer <= 0:
            return
        self.size_animation_from = self.visual_scale()
        self.is_big = is_big
        self.health = 2 if is_big else 1
        self.size_animation_to = self.target_visual_scale()
        self.shrink_timer = PLAYER_SHRINK_FRAMES

    def grow_big(self):
        self.animate_size_to(True)

    def shrink_small(self):
        self.animate_size_to(False)

    def set_size_state(self, is_big):
        self.is_big = is_big
        self.health = 2 if is_big else 1
        self.shrink_timer = 0
        self.size_animation_from = self.target_visual_scale()
        self.size_animation_to = self.target_visual_scale()

    def reset_position(self, reset_health=True):
        self.rect.topleft = self.spawn
        self.vel.update(0, 0)
        self.on_ground = False
        self.death_timer = 0
        self.run_start_timer = 0
        self.run_direction = 0
        self.jump_requested = False
        self.can_glide = False
        self.glide_timer = 0
        self.reset_animation_state()
        if reset_health:
            self.reset_health()

    def request_jump(self):
        self.jump_requested = True

    def update(self, keys, platforms, sounds, invincible=False):
        def key_down(key):
            try:
                return bool(keys[key])
            except (KeyError, IndexError, TypeError):
                return False

        previous = self.rect.copy()
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        if self.shrink_timer > 0:
            self.shrink_timer -= 1
        if self.flap_timer > 0:
            self.flap_timer -= 1
        self.pound_impact = False

        if self.death_timer > 0:
            self.death_timer -= 1
            self.vel.y = min(self.vel.y + GRAVITY, MAX_FALL_SPEED)
            self.rect.y += round(self.vel.y)
            return previous
        if self.cast_timer > 0:
            self.cast_timer -= 1

        self.vel.x = 0
        moving_left = key_down(pygame.K_LEFT) or key_down(pygame.K_a)
        moving_right = key_down(pygame.K_RIGHT) or key_down(pygame.K_d)
        move_direction = 0
        if moving_left and not moving_right:
            move_direction = -1
        elif moving_right and not moving_left:
            move_direction = 1

        if move_direction == 0:
            self.run_start_timer = 0
            self.run_direction = 0
        elif move_direction != self.run_direction:
            self.run_start_timer = 0
            self.run_direction = move_direction

        speed_steps = self.run_start_timer // PLAYER_RUN_ACCEL_INTERVAL_FRAMES
        move_speed = min(PLAYER_MAX_RUN_SPEED, PLAYER_SPEED + speed_steps * PLAYER_RUN_ACCEL_AMOUNT)

        if move_direction < 0:
            self.vel.x = -move_speed
            self.facing = -1
        elif move_direction > 0:
            self.vel.x = move_speed
            self.facing = 1
        if move_direction != 0:
            max_run_timer = PLAYER_RUN_ACCEL_INTERVAL_FRAMES * int((PLAYER_MAX_RUN_SPEED - PLAYER_SPEED) / PLAYER_RUN_ACCEL_AMOUNT)
            self.run_start_timer = min(max_run_timer, self.run_start_timer + 1)
        jump_held = key_down(pygame.K_SPACE)
        if not jump_held:
            self.can_glide = False
            self.glide_timer = 0
        wants_jump = self.jump_requested or jump_held
        self.jump_requested = False
        if wants_jump and self.on_ground:
            jump_multiplier = self.run_jump_multiplier()
            self.vel.y = JUMP_SPEED * jump_multiplier
            self.on_ground = False
            self.double_jump_available = True
            self.can_glide = False
            self.glide_timer = 0
            self.restart_animation("jump")
            sounds.play("jump")

        self.rect.x += round(self.vel.x)
        self.resolve_horizontal(platforms)

        if self.ground_pounding:
            self.vel.y = MUSHROOM_POUND_SPEED
        elif self.can_glide and jump_held and self.vel.y > 0:
            self.vel.y = min(max(self.vel.y + AIR_GLIDE_GRAVITY, AIR_GLIDE_MIN_FALL_SPEED), AIR_GLIDE_MAX_FALL_SPEED)
            self.glide_timer += 1
        else:
            self.vel.y = min(self.vel.y + GRAVITY, MAX_FALL_SPEED)
            if self.glide_timer > 0:
                self.glide_timer = 0
        self.rect.y += round(self.vel.y)
        self.resolve_vertical(platforms)

        if self.rect.top > SCREEN_HEIGHT + 180:
            if invincible:
                self.rect.bottom = -10
                self.vel.y = 2
                self.on_ground = False
                self.ground_pounding = False
                self.can_glide = False
                self.glide_timer = 0
            elif self.die() == "dead":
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
                    self.can_glide = False
                    self.glide_timer = 0
                    self.flap_timer = 0
                    if self.ground_pounding:
                        self.ground_pounding = False
                        self.pound_impact = True
                elif self.vel.y < 0:
                    self.rect.top = platform.bottom
                    self.vel.y = 0

    def hurt(self, element_max_charges=None, element_current_charges=None, element_recharge_timers=None):
        if self.death_timer > 0 or self.invincible_timer > 0:
            return "blocked"
        charged_elements = [element_id for element_id, charges in (element_max_charges or {}).items() if charges > 0]
        if charged_elements:
            lost_element = random.choice(charged_elements)
            element_max_charges[lost_element] -= 1
            if element_current_charges is not None:
                element_current_charges[lost_element] = min(element_current_charges[lost_element], element_max_charges[lost_element])
            if element_recharge_timers is not None and element_current_charges is not None and element_current_charges[lost_element] >= element_max_charges[lost_element]:
                element_recharge_timers[lost_element] = 0
            self.invincible_timer = PLAYER_INVINCIBLE_FRAMES
            self.vel.y = min(self.vel.y, -5)
            if not any(charges > 0 for charges in element_max_charges.values()):
                self.shrink_small()
            return "element_lost", lost_element
        return self.die()

    def try_double_jump(self, sounds):
        if self.on_ground or self.death_timer > 0:
            return False
        self.vel.y = DOUBLE_JUMP_SPEED
        self.can_glide = True
        self.glide_timer = 0
        self.flap_timer = DOUBLE_JUMP_POSE_FRAMES
        self.restart_animation("jump")
        sounds.play("jump")
        return True

    def try_ground_pound(self, sounds):
        if self.on_ground or self.death_timer > 0:
            return False
        self.ground_pounding = True
        self.can_glide = False
        self.glide_timer = 0
        self.flap_timer = 0
        self.vel.x *= 0.35
        self.vel.y = MUSHROOM_POUND_SPEED
        self.restart_animation("punch")
        sounds.play("enemy")
        return True

    def cast_spell(self):
        if self.death_timer <= 0:
            self.cast_timer = CAST_SPELL_FRAMES
            self.restart_animation("cast")

    def die(self):
        if self.death_timer > 0:
            return "blocked"
        self.lives -= 1
        if self.lives <= 0:
            self.pending_full_reset = True
        self.death_timer = 72
        self.invincible_timer = 0
        self.shrink_timer = 0
        self.can_glide = False
        self.glide_timer = 0
        self.cast_timer = 0
        self.restart_animation("fall_down")
        self.vel.update(-2.5, -9)
        return "dead"

    def finish_death(self):
        game_over = self.pending_full_reset
        self.pending_full_reset = False
        self.reset_position()
        return game_over

    def visual_scale(self):
        target_scale = self.target_visual_scale()
        if self.shrink_timer <= 0:
            return target_scale
        progress = 1 - self.shrink_timer / PLAYER_SHRINK_FRAMES
        overshoot = math.sin(progress * math.pi) * 0.12
        return self.size_animation_from + (self.size_animation_to - self.size_animation_from) * progress + overshoot

    def visual_sprite_size(self):
        if self.shrink_timer > 0:
            return max(1, round(PLAYER_BIG_SPRITE_SIZE * self.visual_scale()))
        return PLAYER_BIG_SPRITE_SIZE if self.is_big else PLAYER_SMALL_SPRITE_SIZE

    def projectile_origin(self):
        sprite_size = self.visual_sprite_size()
        return (
            self.rect.centerx + self.facing * 24,
            self.rect.bottom + 10 - sprite_size // 2,
        )

    def run_jump_charged(self):
        return self.run_charge_level() > 0

    def current_run_speed(self):
        speed_steps = self.run_start_timer // PLAYER_RUN_ACCEL_INTERVAL_FRAMES
        return min(PLAYER_MAX_RUN_SPEED, PLAYER_SPEED + speed_steps * PLAYER_RUN_ACCEL_AMOUNT)

    def run_charge_level(self):
        speed = self.current_run_speed()
        if speed >= RUN_CHARGE_LEVEL_2_SPEED:
            return 2
        if speed >= RUN_CHARGE_LEVEL_1_SPEED:
            return 1
        return 0

    def run_jump_multiplier(self):
        charge_level = self.run_charge_level()
        if charge_level >= 2:
            return RUN_CHARGE_LEVEL_2_JUMP_MULTIPLIER
        if charge_level == 1:
            return RUN_CHARGE_LEVEL_1_JUMP_MULTIPLIER
        return 1

    def run_blink_interval(self):
        charge_level = self.run_charge_level()
        if charge_level >= 2:
            return 70
        if charge_level == 1:
            return 140
        return 0

    def current_frame_name(self, ticks, level_complete_timer, sprites=None):
        run_sequence = [
            "run_1",
            "run_1_idle_blend",
            "idle",
            "idle_run_2_blend",
            "run_2",
            "run_2_idle_blend",
            "idle",
            "idle_run_1_blend",
        ]
        has_animated_run = sprites is not None and sprites.has_animation("run")
        if level_complete_timer > 0:
            if not self.on_ground:
                return "jump" if self.vel.y < 0 else "hurt"
            if abs(self.vel.x) > 0:
                return "run" if has_animated_run else run_sequence[(ticks // 75) % len(run_sequence)]
            return "victory"
        if self.death_timer > 0:
            return "hurt"
        if self.cast_timer > 0:
            return "cast"
        if self.ground_pounding:
            return "hurt"
        if self.flap_timer > 0:
            return "jump"
        if self.glide_timer > 0:
            return "idle" if sprites is not None and sprites.has_animation("idle") else "jump"
        if not self.on_ground:
            return "jump" if self.vel.y < 0 else "hurt"
        if abs(self.vel.x) > 0:
            return "run" if has_animated_run else run_sequence[(ticks // 75) % len(run_sequence)]
        return "idle"

    def animation_for_frame(self, frame_name, sprites):
        if frame_name in (
            "run_1",
            "run_1_idle_blend",
            "idle_run_2_blend",
            "run_2",
            "run_2_idle_blend",
            "idle_run_1_blend",
        ) and sprites.has_animation("run"):
            return "run", True
        if frame_name == "idle" and sprites.has_animation("idle"):
            return "idle", True
        if frame_name == "jump" and sprites.has_animation("jump"):
            return "jump", False
        if frame_name == "cast" and sprites.has_animation("cast"):
            return "cast", False
        if frame_name == "cast":
            return "idle", True
        if frame_name == "hurt":
            if self.death_timer > 0:
                if sprites.has_animation("fall_down"):
                    return "fall_down", False
                return frame_name, True
            if self.ground_pounding and sprites.has_animation("punch"):
                return "punch", False
            if sprites.has_animation("jump"):
                return "jump", False
        if frame_name == "victory" and sprites.has_animation("idle"):
            return "idle", True
        return frame_name, True

    def reset_animation_state(self):
        self.animation_name = None
        self.animation_started_ticks = 0
        self.previous_animation_name = None
        self.previous_animation_started_ticks = 0
        self.previous_animation_loop = True
        self.animation_transition_frames = 0

    def restart_animation(self, animation_name):
        if self.animation_name == animation_name:
            self.animation_name = None
            self.animation_transition_frames = 0

    def update_animation_transition(self, sprite_name, loop_animation, ticks):
        if sprite_name == self.animation_name:
            return
        if self.animation_name:
            self.previous_animation_name = self.animation_name
            self.previous_animation_started_ticks = self.animation_started_ticks
            self.previous_animation_loop = self.animation_name in ("idle", "run", "walk")
            self.animation_transition_frames = PLAYER_ANIMATION_CROSSFADE_FRAMES
        else:
            self.previous_animation_name = None
            self.previous_animation_started_ticks = 0
            self.previous_animation_loop = True
            self.animation_transition_frames = 0
        self.animation_name = sprite_name
        self.animation_started_ticks = 0 if loop_animation else ticks

    def prepared_sprite(self, sprite, draw_rect, ticks, sprite_name):
        if not sprite:
            return None, None
        if self.flap_timer > 0 and self.death_timer == 0:
            flap_scale = 1 + math.sin((1 - self.flap_timer / DOUBLE_JUMP_POSE_FRAMES) * math.pi) * 0.12
            sprite = pygame.transform.scale(sprite, (round(sprite.get_width() * flap_scale), round(sprite.get_height() * flap_scale)))
        if self.shrink_timer > 0:
            scaled_size = self.visual_sprite_size()
            sprite = pygame.transform.scale(sprite, (scaled_size, scaled_size))
        sprite_rect = sprite.get_rect()
        sprite_rect.centerx = draw_rect.centerx
        sprite_rect.bottom = draw_rect.bottom + 10
        if self.death_timer > 0 and sprite_name != "fall_down":
            sprite = pygame.transform.rotate(sprite, math.sin(self.death_timer * 0.22) * 18)
            sprite_rect = sprite.get_rect(center=sprite_rect.center)
        blink_interval = self.run_blink_interval()
        if blink_interval > 0 and self.death_timer == 0:
            sprite = sprite.copy()
            if (ticks // blink_interval) % 2 == 0:
                sprite.set_alpha(128)
        return sprite, sprite_rect

    def draw(self, surface, camera_x, sprites, ticks, level_complete_timer):
        draw_rect = self.rect.move(-camera_x, 0)
        frame_name = self.current_frame_name(ticks, level_complete_timer, sprites)
        sprite_name, loop_animation = self.animation_for_frame(frame_name, sprites)
        self.update_animation_transition(sprite_name, loop_animation, ticks)
        use_small_frame = not self.is_big and self.shrink_timer <= 0
        sprite = sprites.get(
            sprite_name,
            self.facing,
            "small" if use_small_frame else "big",
            ticks,
            loop_animation,
            self.animation_started_ticks,
        )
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
            sprite, sprite_rect = self.prepared_sprite(sprite, draw_rect, ticks, sprite_name)
            if self.animation_transition_frames > 0 and self.previous_animation_name:
                previous_sprite = sprites.get(
                    self.previous_animation_name,
                    self.facing,
                    "small" if use_small_frame else "big",
                    ticks,
                    self.previous_animation_loop,
                    self.previous_animation_started_ticks,
                )
                previous_sprite, previous_rect = self.prepared_sprite(previous_sprite, draw_rect, ticks, self.previous_animation_name)
                if previous_sprite:
                    progress = PLAYER_ANIMATION_CROSSFADE_FRAMES - self.animation_transition_frames + 1
                    current_alpha = round(255 * progress / (PLAYER_ANIMATION_CROSSFADE_FRAMES + 1))
                    previous_alpha = 255 - current_alpha
                    previous_sprite = previous_sprite.copy()
                    sprite = sprite.copy()
                    previous_sprite.set_alpha(previous_alpha)
                    sprite.set_alpha(current_alpha)
                    surface.blit(previous_sprite, previous_rect)
                self.animation_transition_frames -= 1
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
        blink_interval = self.run_blink_interval()
        if blink_interval > 0 and self.death_timer == 0 and (ticks // blink_interval) % 2 == 0:
            fade = pygame.Surface(draw_rect.size, pygame.SRCALPHA)
            fade.fill((255, 255, 255, 126))
            surface.blit(fade, draw_rect)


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

        for platform in platforms:
            if platform.top >= self.rect.bottom or platform.bottom <= self.rect.top:
                continue
            if not self.rect.colliderect(platform):
                continue
            if self.direction > 0:
                self.rect.right = platform.left
                self.direction = -1
            else:
                self.rect.left = platform.right
                self.direction = 1
            break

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
        self.timer = 56
        self.duration = 56
        self.done = False

    def update(self):
        self.timer -= 1
        self.pos.y += 1.15
        self.done = self.timer <= 0

    def draw(self, surface, camera_x, effect_sprites=None):
        progress = 1 - self.timer / self.duration
        whirl_phase = progress * math.tau * 1.45
        whirl_x = math.sin(whirl_phase) * 12
        whirl_y = math.cos(whirl_phase * 1.15) * 16 + math.sin(whirl_phase * 0.58) * 7
        growth = 0.5 + progress * 0.5
        fade = max(0, 1 - progress)
        scale = 2.48 * growth * (1 + math.sin(whirl_phase * 1.65) * 0.14)
        alpha = fade * (0.48 + math.cos(whirl_phase * 1.65) * 0.08)
        center_x = round(self.pos.x - camera_x)
        center_y = round(self.pos.y)
        if draw_wind_tornado(surface, camera_x, self.pos.x + whirl_x, self.pos.y - 116 + whirl_y, effect_sprites, scale, alpha):
            return
        for i in range(3):
            width = round((64 + progress * 52 + i * 18) * (1 + math.sin(whirl_phase + i) * 0.08))
            height = round(14 + i * 5)
            rect = pygame.Rect(0, 0, width, height)
            rect.center = (center_x + round(whirl_x * (0.5 + i * 0.2)), center_y - 42 + round(whirl_y * 0.45) + i * 12)
            color = (235, 250, 255, max(0, min(255, round(180 * alpha))))
            gust = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(gust, color, gust.get_rect(), 2)
            surface.blit(gust, rect)


def draw_wind_tornado(surface, camera_x, center_x, top_y, effect_sprites=None, scale=1.0, alpha=1.0):
    sprite = effect_sprites.get("tornado") if effect_sprites else None
    if not sprite:
        return False
    height = max(1, round(78 * scale))
    width = max(1, round(height * sprite.get_width() / sprite.get_height()))
    tornado = pygame.transform.smoothscale(sprite, (width, height))
    tornado.set_alpha(max(0, min(255, round(255 * alpha))))
    rect = tornado.get_rect()
    rect.centerx = round(center_x - camera_x)
    rect.top = round(top_y)
    surface.blit(tornado, rect)
    return True


class RainCloud:
    def __init__(self, start_x, start_y, target_x, target_y, rain_bottom, level=1):
        self.start_pos = pygame.Vector2(start_x, start_y)
        self.target_pos = pygame.Vector2(target_x, target_y)
        self.rain_bottom = rain_bottom
        self.level = max(1, min(MAX_ELEMENT_CHARGES, level))
        self.duration = RAIN_CLOUD_FRAMES + (self.level - 1) * RAIN_CLOUD_LEVEL_EXTRA_FRAMES
        self.timer = self.duration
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
        level_scale = 0.78 + (self.level - 1) * 0.22
        return (0.125 + 0.875 * eased) * level_scale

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
        alpha = max(0, min(255, int(alpha)))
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
        drop_count = 12 + self.level * 4
        for i in range(drop_count):
            column = (i + 0.5) / drop_count
            base_x = x - rain_width / 2 + rain_width * column
            fall_span = max(1, rain_bottom - rain_top)
            fall_phase = ((self.duration - self.timer) * (3.4 + (i % 4) * 0.33) + i * 31) % fall_span
            drop_y = rain_top + fall_phase
            sway = math.sin((self.duration - self.timer + i * 13) * 0.12) * (3 + self.level)
            drop_size = 3 + self.level + (i % 3)
            self.draw_raindrop(surface, base_x + sway, drop_y, drop_size, rain_alpha)


class FirePop:
    def __init__(self, x, y, level=1):
        self.pos = pygame.Vector2(x, y)
        self.timer = 18
        self.duration = 18
        self.done = False
        self.level = max(1, min(MAX_ELEMENT_CHARGES, level))

    def update(self):
        self.timer -= 1
        self.done = self.timer <= 0

    def draw(self, surface, camera_x):
        progress = 1 - self.timer / self.duration
        alpha = max(0, round(210 * self.timer / self.duration))
        center = (round(self.pos.x - camera_x), round(self.pos.y))
        radius = round((7 + progress * 26) * (0.85 + self.level * 0.18))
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
            pygame.draw.line(pop, (255, 238, 156, alpha), start, end, 1 + self.level)
        surface.blit(pop, pop.get_rect(center=center))


class Fireball:
    def __init__(self, x, y, direction, enemy_hits=1):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(FIREBALL_SPEED * direction, 0)
        self.level = max(1, min(MAX_ELEMENT_CHARGES, enemy_hits))
        self.size = FIREBALL_SIZE + (self.level - 1) * 6
        self.rect = pygame.Rect(0, 0, self.size, self.size)
        self.rect.center = (round(x), round(y))
        self.timer = 150
        self.done = False
        self.enemy_hits_remaining = max(1, enemy_hits)

    def update(self, blockers, enemies, effects, fire_pops):
        if self.done:
            return
        self.timer -= 1
        previous_rect = self.rect.copy()
        self.pos += self.vel
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if self.timer <= 0:
            self.done = True
            return
        for blocker in blockers:
            if self.rect.colliderect(blocker):
                fire_pops.append(FirePop(self.rect.centerx, self.rect.centery, self.level))
                self.done = True
                return
        hit_rect = self.rect.union(previous_rect).inflate(FIREBALL_ENEMY_HITBOX_PADDING_X * 2, FIREBALL_ENEMY_HITBOX_PADDING_Y * 2)
        for enemy in enemies:
            enemy_hit_rect = enemy.rect.inflate(FIREBALL_ENEMY_HITBOX_PADDING_X * 2, FIREBALL_ENEMY_HITBOX_PADDING_Y * 2)
            enemy_hit_rect.top -= FIREBALL_ENEMY_HITBOX_TOP_BONUS
            enemy_hit_rect.height += FIREBALL_ENEMY_HITBOX_TOP_BONUS
            if enemy.alive and enemy.defeat_timer == 0 and enemy.blast_timer == 0 and hit_rect.colliderect(enemy_hit_rect):
                enemy.blast_away(1 if self.vel.x >= 0 else -1)
                effects.append(BurstEffect(enemy.rect.centerx, enemy.rect.centery, (255, 108, 81), 8))
                self.enemy_hits_remaining -= 1
                if self.enemy_hits_remaining <= 0:
                    fire_pops.append(FirePop(enemy.rect.centerx, enemy.rect.centery, self.level))
                    self.done = True
                    return

    def draw(self, surface, camera_x):
        draw_x = round(self.pos.x - camera_x)
        draw_y = round(self.pos.y)
        fire_colors = {
            1: ((255, 92, 42), (255, 214, 92), (255, 112, 42)),
            2: ((255, 128, 34), (255, 238, 126), (255, 170, 48)),
            3: ((255, 180, 46), (255, 252, 188), (255, 96, 64)),
        }
        outer, core, glow_color = fire_colors[self.level]
        pulse = 1 + math.sin(pygame.time.get_ticks() * 0.016) * 0.08
        radius = round(self.size * 0.5 * pulse)
        glow_radius = self.size + 8 + self.level * 5
        glow = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*glow_color, 52 + self.level * 22), (glow_radius, glow_radius), glow_radius)
        surface.blit(glow, (draw_x - glow_radius, draw_y - glow_radius))
        for i in range(self.level + 1):
            angle = pygame.time.get_ticks() * 0.012 + i * math.tau / (self.level + 1)
            ember_x = draw_x - round(math.cos(angle) * (radius + 6))
            ember_y = draw_y - round(math.sin(angle) * (radius * 0.45))
            pygame.draw.circle(surface, (*outer, 110), (ember_x, ember_y), max(2, self.level + 1))
        pygame.draw.circle(surface, (*outer, 190), (draw_x, draw_y), radius)
        pygame.draw.circle(surface, (*core, 160), (draw_x - radius // 3, draw_y - radius // 3), max(2, round(radius * 0.58)))


class ElementStone:
    def __init__(self, element_id, color, center):
        self.element_id = element_id
        self.color = color
        self.rect = pygame.Rect(0, 0, ELEMENT_STONE_SIZE, ELEMENT_STONE_SIZE)
        self.rect.center = center
        self.collected = False
        self.effect_seed = sum(ord(char) for char in element_id)

    def reset(self, element_id=None, color=None):
        if element_id and color:
            self.element_id = element_id
            self.color = color
            self.effect_seed = sum(ord(char) for char in element_id)
        self.collected = False

    def update(self, player):
        if self.collected or not self.rect.colliderect(player.rect):
            return False
        self.collected = True
        return True

    def draw(self, surface, camera_x, ticks):
        if self.collected:
            return
        draw_rect = self.rect.move(-camera_x, 0)
        center = draw_rect.center
        pulse = 1 + math.sin(ticks * 0.006 + self.effect_seed) * 0.07
        radius = round((ELEMENT_STONE_SIZE // 2) * pulse)
        self.draw_aura(surface, center, radius, ticks)
        self.draw_element_effects(surface, center, ticks, radius)
        self.draw_orb(surface, center, radius, ticks)

    def draw_aura(self, surface, center, radius, ticks):
        pulse = 1 + math.sin(ticks * 0.01 + self.effect_seed * 0.3) * 0.12
        glow_radius = round((radius + 18) * pulse)
        glow = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        for step in range(4):
            layer_radius = glow_radius - step * 5
            alpha = max(12, 34 - step * 6)
            pygame.draw.circle(glow, (*self.color, alpha), (glow_radius, glow_radius), layer_radius)
        surface.blit(glow, (center[0] - glow_radius, center[1] - glow_radius))

        shadow = pygame.Surface((radius * 3, radius), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 52), shadow.get_rect())
        surface.blit(shadow, (center[0] - radius * 3 // 2, center[1] + radius - 2))

    def draw_element_effects(self, surface, center, ticks, radius):
        tick_phase = ticks * 0.018
        if self.element_id == "air":
            for index in range(3):
                phase = tick_phase + index * math.tau / 3 + self.effect_seed
                ring_radius = radius + 10 + index * 3
                rect = pygame.Rect(0, 0, ring_radius * 2, ring_radius)
                rect.center = (
                    round(center[0] + math.cos(phase) * 3),
                    round(center[1] + math.sin(phase * 1.4) * 5),
                )
                start = phase % math.tau
                pygame.draw.arc(surface, (*self.color, 120), rect, start, start + 1.65, 2)
            return

        for index in range(7):
            phase = tick_phase + index * 1.17 + self.effect_seed * 0.1
            orbit = radius + 8 + (index % 3) * 4
            x = center[0] + math.cos(phase) * orbit
            y = center[1] + math.sin(phase * 1.35) * (orbit * 0.65)
            bob = math.sin(ticks * 0.035 + index) * 3
            particle_center = (round(x), round(y + bob))
            if self.element_id == "fire":
                color = (255, 162, 56, 165)
                pygame.draw.circle(surface, color, particle_center, 2 + index % 2)
                pygame.draw.circle(surface, (255, 238, 142, 130), particle_center, 1)
            elif self.element_id == "earth":
                color = (122, 220, 92, 150)
                leaf = [
                    (particle_center[0], particle_center[1] - 3),
                    (particle_center[0] + 3, particle_center[1]),
                    (particle_center[0], particle_center[1] + 3),
                    (particle_center[0] - 2, particle_center[1]),
                ]
                pygame.draw.polygon(surface, color, leaf)
            elif self.element_id == "water":
                color = (116, 206, 255, 150)
                pygame.draw.circle(surface, color, particle_center, 3)
                pygame.draw.circle(surface, (236, 252, 255, 125), (particle_center[0] - 1, particle_center[1] - 1), 1)

    def draw_orb(self, surface, center, radius, ticks):
        size = radius * 2 + 12
        orb = pygame.Surface((size, size), pygame.SRCALPHA)
        orb_center = (size // 2, size // 2)
        dark = tuple(max(0, round(channel * 0.44)) for channel in self.color)
        mid = tuple(min(255, round(channel * 1.04 + 18)) for channel in self.color)
        light = tuple(min(255, round(channel * 1.34 + 45)) for channel in self.color)

        for step in range(radius, 0, -1):
            t = 1 - step / radius
            light_bias = min(1, t * 1.15)
            color = tuple(round(dark[i] * (1 - light_bias) + mid[i] * light_bias) for i in range(3))
            offset_x = round(-4 * t)
            offset_y = round(-5 * t)
            pygame.draw.circle(orb, (*color, 235), (orb_center[0] + offset_x, orb_center[1] + offset_y), step)

        pygame.draw.circle(orb, (*light, 85), (orb_center[0] - radius // 3, orb_center[1] - radius // 3), radius // 2)
        pygame.draw.circle(orb, (255, 246, 178, 230), orb_center, radius, 2)
        pygame.draw.circle(orb, (255, 255, 248, 238), (orb_center[0] - radius // 3, orb_center[1] - radius // 3), max(3, radius // 4))
        pygame.draw.circle(orb, (255, 255, 255, 130), (orb_center[0] - radius // 2, orb_center[1] - radius // 2), max(1, radius // 8))

        shimmer_angle = ticks * 0.035 + self.effect_seed
        shimmer_x = orb_center[0] + round(math.cos(shimmer_angle) * radius * 0.45)
        shimmer_y = orb_center[1] + round(math.sin(shimmer_angle) * radius * 0.28)
        pygame.draw.circle(orb, (255, 255, 230, 100), (shimmer_x, shimmer_y), max(2, radius // 6))
        surface.blit(orb, (center[0] - size // 2, center[1] - size // 2))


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
