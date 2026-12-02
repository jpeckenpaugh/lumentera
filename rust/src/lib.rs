#![allow(static_mut_refs)]

//! Deterministic Lumentera kernel for the Rust/WASM spike.
//!
//! The guest owns the simulation and an RGBA8888 framebuffer. It knows nothing
//! about the DOM, network, wall clock, or audio devices. The JS hypervisor feeds
//! decoded sprites into sprite slots, swaps world themes, and plays the sound
//! cues returned by `app_tick`.

use std::vec::Vec;

const W: usize = 1280;
const H: usize = 720;
const LEVEL_W: f32 = 3600.0;
const GROUND_Y: f32 = 610.0;
const PLAYER_W: f32 = 34.0;
const PLAYER_H: f32 = 44.0;
const GRAVITY: f32 = 0.75;
const MAX_FALL: f32 = 18.0;
const JUMP_SPEED: f32 = -18.75;
const WALK_SPEED: f32 = 6.0;
const RUN_SPEED_1: f32 = 7.5;
const RUN_SPEED_2: f32 = 10.0;
const RUN_CHARGE_INTERVAL: u32 = 30;
const JUMP_MULT_1: f32 = 1.414_213_6;
const JUMP_MULT_2: f32 = 1.732_050_8;
const DOUBLE_JUMP_SPEED: f32 = -16.5;
const GLIDE_GRAVITY: f32 = 0.18;
const GLIDE_MAX_FALL: f32 = 4.2;
const GLIDE_MIN_FALL: f32 = 1.0;
const POUND_SPEED: f32 = 22.0;
const RAIN_CLOUD_RISE_FRAMES: f32 = 44.0;
const RAIN_CLOUD_WIDTH: f32 = 224.0;
const RAIN_AREA_WIDTH: f32 = 168.0;
const ABILITY_COOLDOWN: i32 = 300;
const MAX_CHARGES: u8 = 3;
const ENEMY_W: f32 = 34.0;
const ENEMY_H: f32 = 30.0;

const MAX_SPRITES: usize = 64;
const MAX_SPRITE_DIM: usize = 1024;
const STAGING_BYTES: usize = MAX_SPRITE_DIM * MAX_SPRITE_DIM * 4;

const S_HERO_IDLE: usize = 0;
const S_HERO_RUN1: usize = 1;
const S_HERO_RUN2: usize = 2;
const S_HERO_JUMP: usize = 3;
const S_ENEMY0: usize = 4;
const S_ENEMY1: usize = 5;
const S_ENEMY2: usize = 6;
const S_DEAD: usize = 7;
const S_BABY: usize = 8;
const S_SPORE: usize = 9;
const S_GOAL: usize = 10;
const S_GRASS: usize = 11;
const S_HILL: usize = 12;
const S_CLOUD: usize = 13;
const S_TREE_BG: usize = 14;
const S_BUSH: usize = 15;
const S_TUFT: usize = 16;
const S_FONT: usize = 17;
const S_REFINERY: usize = 18;
const S_TORNADO: usize = 19;
const FONT_COLS: i32 = 12;
const FONT_CELL_W: i32 = 24;
const FONT_CELL_H: i32 = 32;
const FONT_ADVANCE: i32 = 15;

const SND_JUMP: u32 = 1 << 0;
const SND_SPORE: u32 = 1 << 1;
const SND_ENEMY: u32 = 1 << 2;
const SND_COMPLETE: u32 = 1 << 3;
const SND_HURT: u32 = 1 << 4;
const SND_FIRE: u32 = 1 << 5;
const SND_RAIN: u32 = 1 << 6;
const SND_POUND: u32 = 1 << 7;
const SND_PIPE: u32 = 1 << 8;

const INPUT_LEFT: u32 = 1 << 0;
const INPUT_RIGHT: u32 = 1 << 1;
const INPUT_JUMP_HELD: u32 = 1 << 2;
const INPUT_JUMP_PRESSED: u32 = 1 << 3;
const INPUT_DOWN_PRESSED: u32 = 1 << 4;
const INPUT_UP_PRESSED: u32 = 1 << 5;
const INPUT_FIRE_PRESSED: u32 = 1 << 6;

const GROUND_SEGMENTS: [(f32, f32); 3] = [(0.0, 1200.0), (1350.0, 2400.0), (2550.0, LEVEL_W)];
const GAPS: [(f32, f32); 2] = [(1200.0, 1350.0), (2400.0, 2550.0)];
const PLATFORMS: [(f32, f32, f32, f32); 7] = [
    (300.0, 470.0, 120.0, 24.0),
    (700.0, 360.0, 210.0, 24.0),
    (880.0, 470.0, 135.0, 24.0),
    (1600.0, 400.0, 180.0, 24.0),
    (2000.0, 470.0, 160.0, 24.0),
    (2700.0, 400.0, 180.0, 24.0),
    (3150.0, 470.0, 140.0, 24.0),
];
const GOAL_X: f32 = 3300.0;
const GOAL_Y: f32 = GROUND_Y - 360.0;
const GOAL_W: f32 = 270.0;
const GOAL_H: f32 = 360.0;

const PIPE_X: f32 = 1500.0;
const PIPE_W: f32 = 95.0;
const PIPE_H: f32 = 78.0;
const PIPE_Y: f32 = GROUND_Y - PIPE_H;
const UNDER_LEFT: f32 = 70.0;
const UNDER_TOP: f32 = 92.0;
const UNDER_RIGHT: f32 = 1210.0;
const UNDER_BOTTOM: f32 = 610.0;
const UNDER_SPAWN_X: f32 = 175.0;
const WALL_PIPE_X: f32 = 1150.0;
const WALL_PIPE_W: f32 = 60.0;
const TRANSITION_FRAMES: i32 = 30;
const RESTORE_FRAMES: i32 = 120;
const UNDER_PLATFORMS: [(f32, f32, f32, f32); 2] = [
    (300.0, 470.0, 200.0, 24.0),
    (820.0, 360.0, 220.0, 24.0),
];

#[inline]
const fn rgba(r: u8, g: u8, b: u8, a: u8) -> u32 {
    ((a as u32) << 24) | ((b as u32) << 16) | ((g as u32) << 8) | (r as u32)
}

const SKY_TOP: (u8, u8, u8) = (86, 164, 224);
const SKY_BOTTOM: (u8, u8, u8) = (184, 229, 242);
const DIRT: u32 = rgba(130, 88, 50, 255);
const GROUND: u32 = rgba(70, 190, 92, 255);
const PLATFORM: u32 = rgba(180, 88, 56, 255);
const PIT: u32 = rgba(28, 20, 16, 255);
const RAIN_DROP: u32 = rgba(96, 170, 255, 255);
const FIRE_HOT: u32 = rgba(255, 220, 90, 255);
const FIRE_CORE: u32 = rgba(236, 92, 38, 255);

#[derive(Clone, Copy)]
struct Rect {
    x: f32,
    y: f32,
    w: f32,
    h: f32,
}

impl Rect {
    const fn new(x: f32, y: f32, w: f32, h: f32) -> Self {
        Self { x, y, w, h }
    }

    fn intersects(&self, other: &Rect) -> bool {
        self.x < other.x + other.w
            && self.x + self.w > other.x
            && self.y < other.y + other.h
            && self.y + self.h > other.y
    }
}

struct Sprite {
    w: usize,
    h: usize,
    px: Vec<u32>,
}

struct Player {
    x: f32,
    y: f32,
    vx: f32,
    vy: f32,
    on_ground: bool,
    facing: i32,
    invincible: i32,
    run_ticks: u32,
    can_glide: bool,
    double_jump_available: bool,
    pounding: bool,
}

impl Player {
    fn new() -> Self {
        Self {
            x: 70.0,
            y: GROUND_Y - PLAYER_H,
            vx: 0.0,
            vy: 0.0,
            on_ground: false,
            facing: 1,
            invincible: 0,
            run_ticks: 0,
            can_glide: false,
            double_jump_available: true,
            pounding: false,
        }
    }

    fn rect(&self) -> Rect {
        Rect::new(self.x, self.y, PLAYER_W, PLAYER_H)
    }
}

struct Enemy {
    x: f32,
    y: f32,
    vx: f32,
    alive: bool,
    defeat_timer: i32,
    stun: i32,
    min_x: f32,
    max_x: f32,
    anim: u32,
}

impl Enemy {
    fn new(x: f32, min_x: f32, max_x: f32, vx: f32) -> Self {
        Self {
            x,
            y: GROUND_Y - ENEMY_H,
            vx,
            alive: true,
            defeat_timer: 0,
            stun: 0,
            min_x,
            max_x,
            anim: 0,
        }
    }

    fn rect(&self) -> Rect {
        Rect::new(self.x, self.y, ENEMY_W, ENEMY_H)
    }
}

struct Mushroom {
    x: f32,
    y: f32,
    state: u8, // 0 = dead, 1 = baby, 2 = spent
    timer: i32,
    released: bool,
}

impl Mushroom {
    fn new(x: f32) -> Self {
        Self {
            x,
            y: GROUND_Y,
            state: 0,
            timer: 0,
            released: false,
        }
    }
}

struct Fireball {
    x: f32,
    y: f32,
    vx: f32,
    timer: i32,
}

struct Particle {
    x: f32,
    y: f32,
    vx: f32,
    vy: f32,
    life: i32,
    color: u32,
}

struct RainCloud {
    start_x: f32,
    start_y: f32,
    target_x: f32,
    target_y: f32,
    rain_bottom: f32,
    timer: i32,
    duration: i32,
    level: i32,
}

struct AirGust {
    x: f32,
    y: f32,
    timer: i32,
    duration: i32,
}

struct FirePop {
    x: f32,
    y: f32,
    timer: i32,
    duration: i32,
}

impl RainCloud {
    fn progress(&self) -> f32 {
        1.0 - self.timer as f32 / self.duration as f32
    }

    fn rise(&self) -> f32 {
        (self.progress() * self.duration as f32 / RAIN_CLOUD_RISE_FRAMES).min(1.0)
    }

    fn current_pos(&self) -> (f32, f32) {
        let eased = 1.0 - (1.0 - self.rise()).powi(3);
        (
            self.start_x + (self.target_x - self.start_x) * eased,
            self.start_y + (self.target_y - self.start_y) * eased,
        )
    }

    fn scale(&self) -> f32 {
        let eased = 1.0 - (1.0 - self.rise()).powi(3);
        let level_scale = 0.78 + (self.level - 1) as f32 * 0.22;
        (0.125 + 0.875 * eased) * level_scale
    }
}

struct Spore {
    x: f32,
    y: f32,
    base_y: f32,
    phase: f32,
    collected: bool,
}

struct Game {
    player: Player,
    enemies: Vec<Enemy>,
    under_enemies: Vec<Enemy>,
    mushrooms: Vec<Mushroom>,
    fireballs: Vec<Fireball>,
    rain: Vec<RainCloud>,
    air_gusts: Vec<AirGust>,
    fire_pops: Vec<FirePop>,
    particles: Vec<Particle>,
    spores: Vec<Spore>,
    score: u32,
    lives: i32,
    ticks: u32,
    complete: bool,
    restore_timer: i32,
    camera: f32,
    shake: i32,
    sounds: u32,
    seed: u32,
    world: u8,
    stage: u8,
    area: u8,
    transition: i32,
    transition_target: u8,
    charges: [u8; 4],
    cooldowns: [i32; 4],
}

impl Game {
    fn new(seed: u32) -> Self {
        Self {
            player: Player::new(),
            enemies: make_enemies(1),
            under_enemies: make_under_enemies(),
            mushrooms: make_mushrooms(),
            fireballs: Vec::new(),
            rain: Vec::new(),
            air_gusts: Vec::new(),
            fire_pops: Vec::new(),
            particles: Vec::new(),
            spores: make_spores(),
            score: 0,
            lives: 5,
            ticks: 0,
            complete: false,
            restore_timer: 0,
            camera: 0.0,
            shake: 0,
            sounds: 0,
            seed,
            world: 0,
            stage: 1,
            area: 0,
            transition: 0,
            transition_target: 0,
            charges: [MAX_CHARGES; 4],
            cooldowns: [0; 4],
        }
    }

    fn tick(&mut self, input: u32) -> u32 {
        self.ticks = self.ticks.wrapping_add(1);
        self.sounds = 0;
        if self.shake > 0 {
            self.shake -= 1;
        }
        if self.complete {
            if self.restore_timer > 0 {
                self.restore_timer -= 1;
            }
            return 0;
        }
        if self.transition > 0 {
            self.transition -= 1;
            if self.transition == TRANSITION_FRAMES / 2 {
                self.apply_area_switch();
            }
            if self.transition == 0 {
                self.transition_target = self.area;
            }
            return self.sounds;
        }

        let left = input & INPUT_LEFT != 0;
        let right = input & INPUT_RIGHT != 0;
        let jump_held = input & INPUT_JUMP_HELD != 0;
        let jump_pressed = input & INPUT_JUMP_PRESSED != 0;
        let down_pressed = input & INPUT_DOWN_PRESSED != 0;
        let up_pressed = input & INPUT_UP_PRESSED != 0;
        let fire_pressed = input & INPUT_FIRE_PRESSED != 0;
        let prev_bottom = self.player.y + PLAYER_H;

        if self.player.invincible > 0 {
            self.player.invincible -= 1;
        }

        if left != right {
            self.player.run_ticks = self.player.run_ticks.saturating_add(1);
        } else {
            self.player.run_ticks = 0;
        }
        let run_level = if self.player.run_ticks >= RUN_CHARGE_INTERVAL * 2 {
            2
        } else if self.player.run_ticks >= RUN_CHARGE_INTERVAL {
            1
        } else {
            0
        };
        let speed = match run_level {
            2 => RUN_SPEED_2,
            1 => RUN_SPEED_1,
            _ => WALK_SPEED,
        };
        let target = if left && !right {
            -speed
        } else if right && !left {
            speed
        } else {
            0.0
        };
        if left != right {
            self.player.vx += (target - self.player.vx) * 0.25;
        } else {
            self.player.vx *= 0.72;
        }
        if self.player.vx.abs() < 0.05 {
            self.player.vx = 0.0;
        }
        if self.player.vx > 0.1 {
            self.player.facing = 1;
        } else if self.player.vx < -0.1 {
            self.player.facing = -1;
        }

        if jump_pressed && self.player.on_ground {
            let mult = match run_level {
                2 => JUMP_MULT_2,
                1 => JUMP_MULT_1,
                _ => 1.0,
            };
            self.player.vy = JUMP_SPEED * mult;
            self.player.on_ground = false;
            self.player.pounding = false;
            self.sounds |= SND_JUMP;
        } else if jump_pressed
            && !self.player.on_ground
            && self.player.double_jump_available
            && self.use_charge(2)
        {
            self.player.vy = DOUBLE_JUMP_SPEED;
            self.player.double_jump_available = false;
            self.player.can_glide = true;
            self.player.pounding = false;
            self.sounds |= SND_JUMP;
            self.air_gusts.push(AirGust {
                x: self.player.x + PLAYER_W * 0.5,
                y: self.player.y + PLAYER_H,
                timer: 56,
                duration: 56,
            });
        }

        if down_pressed && !self.player.on_ground && !self.player.pounding && self.use_charge(0) {
            self.player.pounding = true;
            self.player.vy = POUND_SPEED;
            self.player.vx *= 0.35;
            self.player.can_glide = false;
            self.sounds |= SND_POUND;
        }

        if up_pressed && self.use_charge(1) {
            let center_x = self.player.x + PLAYER_W * 0.5;
            self.rain.push(RainCloud {
                start_x: center_x - self.player.facing as f32 * 26.0,
                start_y: self.player.y + PLAYER_H * 0.5 - 8.0,
                target_x: center_x,
                target_y: self.player.y - 208.0,
                rain_bottom: GROUND_Y,
                timer: 180,
                duration: 180,
                level: 1,
            });
            self.sounds |= SND_RAIN;
        }

        if fire_pressed && self.use_charge(3) {
            self.fireballs.push(Fireball {
                x: self.player.x + PLAYER_W * 0.5 + self.player.facing as f32 * 24.0,
                y: self.player.y + PLAYER_H + 10.0 - 80.0,
                vx: 9.0 * self.player.facing as f32,
                timer: 120,
            });
            self.sounds |= SND_FIRE;
        }

        if self.player.pounding {
            self.player.vy = POUND_SPEED;
        } else if !self.player.on_ground && jump_held && self.player.can_glide && self.player.vy > 0.0 {
            self.player.vy =
                (self.player.vy + GLIDE_GRAVITY).clamp(GLIDE_MIN_FALL, GLIDE_MAX_FALL);
        } else {
            self.player.vy = (self.player.vy + GRAVITY).min(MAX_FALL);
        }

        let solids = if self.area == 0 {
            surface_solids()
        } else {
            underground_solids()
        };

        self.player.x += self.player.vx;
        for solid in solids.iter() {
            if self.player.rect().intersects(solid) {
                if self.player.vx > 0.0 {
                    self.player.x = solid.x - PLAYER_W;
                } else if self.player.vx < 0.0 {
                    self.player.x = solid.x + solid.w;
                }
                self.player.vx = 0.0;
            }
        }
        let (min_x, max_x) = if self.area == 0 {
            (0.0, LEVEL_W - PLAYER_W)
        } else {
            (UNDER_LEFT, UNDER_RIGHT - PLAYER_W)
        };
        self.player.x = self.player.x.clamp(min_x, max_x);

        let was_pounding = self.player.pounding;
        self.player.on_ground = false;
        self.player.y += self.player.vy;
        let mut landed = false;
        for solid in solids.iter() {
            if self.player.rect().intersects(solid) {
                if self.player.vy > 0.0 {
                    self.player.y = solid.y - PLAYER_H;
                    self.player.vy = 0.0;
                    self.player.on_ground = true;
                    landed = true;
                } else if self.player.vy < 0.0 {
                    self.player.y = solid.y + solid.h;
                    self.player.vy = 0.0;
                }
            }
        }
        if landed {
            self.player.double_jump_available = true;
            self.player.can_glide = false;
            if was_pounding {
                self.player.pounding = false;
                self.shake = 20;
                self.sounds |= SND_POUND;
                self.stun_nearby();
                self.spawn_burst(
                    self.player.x + PLAYER_W * 0.5,
                    self.player.y + PLAYER_H,
                    rgba(78, 155, 74, 255),
                    14,
                    3.0,
                );
            }
        }

        if self.area == 0 && down_pressed && self.player.on_ground && self.on_surface_pipe() {
            self.begin_transition(1);
            return self.sounds;
        }
        if self.area == 1 && self.player.on_ground && self.player.x + PLAYER_W >= WALL_PIPE_X {
            self.begin_transition(0);
            return self.sounds;
        }

        let player_rect = self.player.rect();
        if self.area == 0 {
        advance_enemies(&mut self.enemies);

        let mut lost_life = false;
        let mut bursts: Vec<(f32, f32, u32, u32)> = Vec::new();
        for enemy in self.enemies.iter_mut() {
            if !enemy.alive || enemy.defeat_timer > 0 {
                continue;
            }
            if player_rect.intersects(&enemy.rect()) {
                if self.player.vy > 0.0 && prev_bottom <= enemy.y + 10.0 {
                    enemy.defeat_timer = 28;
                    enemy.stun = 0;
                    self.player.vy = JUMP_SPEED * 0.55;
                    self.sounds |= SND_ENEMY;
                    bursts.push((
                        enemy.x + ENEMY_W * 0.5,
                        enemy.y + ENEMY_H * 0.5,
                        rgba(255, 220, 90, 255),
                        8,
                    ));
                } else if enemy.stun <= 0 && self.player.invincible <= 0 {
                    self.player.invincible = 120;
                    self.player.vx = -(self.player.facing as f32) * 4.0;
                    self.player.vy = -5.0;
                    self.lives -= 1;
                    self.sounds |= SND_HURT;
                    lost_life = true;
                }
            }
        }
        if lost_life && self.lives <= 0 {
            self.full_reset();
            return self.sounds;
        }
        for (x, y, color, count) in bursts {
            self.spawn_burst(x, y, color, count, 2.5);
        }

        self.update_mushrooms(player_rect);

        let mut spore_bursts: Vec<(f32, f32, u32, u32)> = Vec::new();
        for spore in self.spores.iter_mut() {
            if spore.collected {
                continue;
            }
            spore.y = spore.base_y + (self.ticks as f32 * 0.05 + spore.phase).sin() * 4.0;
            let rect = Rect::new(spore.x - 11.0, spore.y - 11.0, 22.0, 22.0);
            if player_rect.intersects(&rect) {
                spore.collected = true;
                self.score += 1;
                self.sounds |= SND_SPORE;
                spore_bursts.push((spore.x, spore.y, rgba(255, 242, 160, 255), 6));
            }
        }
        for (x, y, color, count) in spore_bursts {
            self.spawn_burst(x, y, color, count, 1.6);
        }

        for fireball in self.fireballs.iter_mut() {
            if fireball.timer <= 0 {
                continue;
            }
            fireball.x += fireball.vx;
            fireball.timer -= 1;
            let rect = Rect::new(fireball.x - 17.0, fireball.y - 17.0, 34.0, 34.0);
            for enemy in self.enemies.iter_mut() {
                let enemy_hit = Rect::new(
                    enemy.x - 10.0,
                    enemy.y - 26.0,
                    ENEMY_W + 20.0,
                    ENEMY_H + 34.0,
                );
                if enemy.alive && enemy.defeat_timer == 0 && rect.intersects(&enemy_hit) {
                    enemy.defeat_timer = 28;
                    enemy.stun = 0;
                    fireball.timer = 0;
                    self.sounds |= SND_ENEMY;
                    self.fire_pops.push(FirePop {
                        x: enemy.x + ENEMY_W * 0.5,
                        y: enemy.y + ENEMY_H * 0.5,
                        timer: 18,
                        duration: 18,
                    });
                }
            }
            if fireball.x < -40.0 || fireball.x > LEVEL_W + 40.0 {
                fireball.timer = 0;
                self.fire_pops.push(FirePop {
                    x: fireball.x,
                    y: fireball.y,
                    timer: 18,
                    duration: 18,
                });
            }
        }
        self.fireballs.retain(|f| f.timer > 0);

        for cloud in self.rain.iter_mut() {
            if cloud.timer > 0 {
                cloud.timer -= 1;
            }
            if cloud.timer % 20 == 0 {
                let (cloud_x, _) = cloud.current_pos();
                let radius = 96.0 * cloud.scale();
                for mushroom in self.mushrooms.iter_mut() {
                    if mushroom.state == 1
                        && !mushroom.released
                        && (mushroom.x - cloud_x).abs() < radius
                    {
                        mushroom.released = true;
                        mushroom.timer = 34;
                        self.score += 5;
                        self.sounds |= SND_SPORE;
                    }
                }
            }
        }
        self.rain.retain(|c| c.timer > 0);

        for gust in self.air_gusts.iter_mut() {
            gust.timer -= 1;
            gust.y += 1.15;
        }
        self.air_gusts.retain(|g| g.timer > 0);

        for pop in self.fire_pops.iter_mut() {
            pop.timer -= 1;
        }
        self.fire_pops.retain(|p| p.timer > 0);
        }

        if self.area == 1 {
            advance_enemies(&mut self.under_enemies);
            let mut bursts: Vec<(f32, f32, u32, u32)> = Vec::new();
            let mut lost_life = false;
            for enemy in self.under_enemies.iter_mut() {
                if !enemy.alive || enemy.defeat_timer > 0 {
                    continue;
                }
                if player_rect.intersects(&enemy.rect()) {
                    if self.player.vy > 0.0 && prev_bottom <= enemy.y + 10.0 {
                        enemy.defeat_timer = 28;
                        enemy.stun = 0;
                        self.player.vy = JUMP_SPEED * 0.55;
                        self.sounds |= SND_ENEMY;
                        bursts.push((
                            enemy.x + ENEMY_W * 0.5,
                            enemy.y + ENEMY_H * 0.5,
                            rgba(255, 220, 90, 255),
                            8,
                        ));
                    } else if enemy.stun <= 0 && self.player.invincible <= 0 {
                        self.player.invincible = 120;
                        self.player.vx = -(self.player.facing as f32) * 4.0;
                        self.player.vy = -5.0;
                        self.lives -= 1;
                        self.sounds |= SND_HURT;
                        lost_life = true;
                    }
                }
            }
            if lost_life && self.lives <= 0 {
                self.full_reset();
                return self.sounds;
            }
            for (x, y, color, count) in bursts {
                self.spawn_burst(x, y, color, count, 2.5);
            }
        }

        for particle in self.particles.iter_mut() {
            particle.x += particle.vx;
            particle.y += particle.vy;
            particle.vy += 0.22;
            particle.life -= 1;
        }
        self.particles.retain(|p| p.life > 0);

        if self.area == 1 {
            self.update_mushrooms(player_rect);
        }

        if self.player.y > 820.0 {
            self.lives -= 1;
            self.sounds |= SND_HURT;
            if self.lives <= 0 {
                self.full_reset();
                return self.sounds;
            }
            self.respawn_player();
        }

        if self.area == 0 {
            let goal = Rect::new(GOAL_X, GOAL_Y, GOAL_W, GOAL_H);
            if !self.complete && self.player.rect().intersects(&goal) {
                self.complete = true;
                self.restore_timer = RESTORE_FRAMES;
                self.sounds |= SND_COMPLETE;
                self.spawn_burst(
                    GOAL_X + GOAL_W * 0.5,
                    GOAL_Y + 180.0,
                    rgba(255, 108, 81, 255),
                    20,
                    3.0,
                );
            }
        }

        for i in 0..4 {
            if self.charges[i] < MAX_CHARGES {
                if self.cooldowns[i] > 0 {
                    self.cooldowns[i] -= 1;
                }
                if self.cooldowns[i] <= 0 {
                    self.charges[i] += 1;
                    self.cooldowns[i] = if self.charges[i] < MAX_CHARGES {
                        ABILITY_COOLDOWN
                    } else {
                        0
                    };
                }
            }
        }

        let target_camera = if self.area == 0 {
            (self.player.x + PLAYER_W * 0.5 - W as f32 * 0.5).clamp(0.0, LEVEL_W - W as f32)
        } else {
            0.0
        };
        self.camera += (target_camera - self.camera) * 0.15;

        self.sounds
    }

    fn update_mushrooms(&mut self, player_rect: Rect) {
        let mut bursts: Vec<(f32, f32, u32, u32)> = Vec::new();
        for mushroom in self.mushrooms.iter_mut() {
            match mushroom.state {
                0 => {
                    let trigger = Rect::new(
                        mushroom.x - 5.0,
                        mushroom.y - 34.0 - 4.0,
                        58.0 + 10.0,
                        34.0 + 8.0,
                    );
                    if player_rect.intersects(&trigger) {
                        mushroom.state = 1;
                        mushroom.timer = 0;
                        self.sounds |= SND_SPORE;
                        bursts.push((
                            mushroom.x + 29.0,
                            mushroom.y - 17.0,
                            rgba(255, 214, 69, 255),
                            10,
                        ));
                    }
                }
                1 => {
                    mushroom.timer += 1;
                    if mushroom.timer >= 34 && !mushroom.released {
                        mushroom.released = true;
                        self.score += 2 + ((mushroom.x as i32).max(0) / 7 % 2) as u32;
                        self.sounds |= SND_SPORE;
                        bursts.push((
                            mushroom.x + 27.0,
                            mushroom.y - 24.0,
                            rgba(255, 242, 160, 255),
                            6,
                        ));
                    }
                }
                _ => {}
            }
        }
        for (x, y, color, count) in bursts {
            self.spawn_burst(x, y, color, count, 2.0);
        }
    }

    fn apply_stage(&mut self) {
        self.enemies = make_enemies(self.stage);
        self.under_enemies = make_under_enemies();
        self.spores = make_spores();
    }

    fn spawn_burst(&mut self, x: f32, y: f32, color: u32, count: u32, speed: f32) {
        use std::f32::consts::TAU;
        for i in 0..count {
            let angle = (i as f32 / count as f32) * TAU;
            let jitter = 0.6 + (i % 3) as f32 * 0.18;
            self.particles.push(Particle {
                x,
                y,
                vx: angle.cos() * speed * jitter,
                vy: angle.sin() * speed * jitter - 1.2,
                life: 24 + (i % 5) as i32 * 4,
                color,
            });
        }
    }

    fn use_charge(&mut self, index: usize) -> bool {        if self.charges[index] == 0 {
            return false;
        }
        self.charges[index] -= 1;
        self.cooldowns[index] = ABILITY_COOLDOWN;
        true
    }

    fn begin_transition(&mut self, target: u8) {
        if self.transition > 0 {
            return;
        }
        self.transition = TRANSITION_FRAMES;
        self.transition_target = target;
        self.sounds |= SND_PIPE;
    }

    fn apply_area_switch(&mut self) {
        self.player.vx = 0.0;
        self.player.vy = 0.0;
        self.player.on_ground = false;
        self.player.pounding = false;
        self.player.can_glide = false;
        self.fireballs.clear();
        self.rain.clear();
        self.air_gusts.clear();
        self.fire_pops.clear();
        if self.transition_target == 1 {
            self.area = 1;
            self.player.x = UNDER_SPAWN_X;
            self.player.y = UNDER_BOTTOM - PLAYER_H;
            self.camera = 0.0;
        } else {
            self.area = 0;
            self.player.x = PIPE_X + PIPE_W * 0.5 - PLAYER_W * 0.5;
            self.player.y = PIPE_Y - PLAYER_H;
            self.camera = (self.player.x + PLAYER_W * 0.5 - W as f32 * 0.5)
                .clamp(0.0, LEVEL_W - W as f32);
        }
    }

    fn on_surface_pipe(&self) -> bool {
        let r = self.player.rect();
        let center = r.x + PLAYER_W * 0.5;
        self.player.on_ground
            && center >= PIPE_X + PIPE_W * 0.25
            && center <= PIPE_X + PIPE_W * 0.75
            && (r.y + PLAYER_H - PIPE_Y).abs() <= 3.0
    }

    fn stun_nearby(&mut self) {
        let center = self.player.x + PLAYER_W * 0.5;
        let enemies = if self.area == 1 {
            &mut self.under_enemies
        } else {
            &mut self.enemies
        };
        for enemy in enemies.iter_mut() {
            if enemy.alive && (enemy.x - center).abs() < 280.0 {
                enemy.stun = 120;
            }
        }
    }

    fn respawn_player(&mut self) {
        self.player = Player::new();
        if self.area == 1 {
            self.player.x = UNDER_SPAWN_X;
            self.player.y = UNDER_BOTTOM - PLAYER_H;
        }
        self.player.invincible = 90;
        self.player.double_jump_available = true;
        self.camera = 0.0;
        self.fireballs.clear();
        self.rain.clear();
        self.air_gusts.clear();
        self.fire_pops.clear();
    }

    fn full_reset(&mut self) {
        let seed = self.seed;
        let world = self.world;
        let stage = self.stage;
        *self = Game::new(seed);
        self.world = world;
        self.stage = stage;
        self.apply_stage();
    }

    fn state_hash(&self) -> u32 {
        let mut h: u32 = 0x811c_9dc5;
        let mut mix = |value: u32| {
            h ^= value;
            h = h.wrapping_mul(0x0100_0193);
        };
        mix(self.ticks);
        mix(self.world as u32);
        mix(self.stage as u32);
        mix(self.area as u32);
        mix(self.transition as u32);
        mix(self.player.x.to_bits());
        mix(self.player.y.to_bits());
        mix(self.player.vx.to_bits());
        mix(self.player.vy.to_bits());
        mix(self.player.facing as u32);
        mix(self.player.invincible as u32);
        mix(self.player.on_ground as u32);
        mix(self.player.run_ticks);
        mix(self.player.pounding as u32);
        mix(self.player.can_glide as u32);
        mix(self.player.double_jump_available as u32);
        mix(self.score);
        mix(self.lives as u32);
        mix(self.complete as u32);
        mix(self.restore_timer as u32);
        mix(self.camera.to_bits());
        for charge in self.charges {
            mix(charge as u32);
        }
        for cooldown in self.cooldowns {
            mix(cooldown as u32);
        }
        for enemy in self.enemies.iter() {
            mix(enemy.x.to_bits());
            mix(enemy.y.to_bits());
            mix(enemy.alive as u32);
            mix(enemy.defeat_timer as u32);
            mix(enemy.stun as u32);
        }
        for enemy in self.under_enemies.iter() {
            mix(enemy.x.to_bits());
            mix(enemy.y.to_bits());
            mix(enemy.alive as u32);
            mix(enemy.defeat_timer as u32);
            mix(enemy.stun as u32);
        }
        for mushroom in self.mushrooms.iter() {
            mix(mushroom.x.to_bits());
            mix(mushroom.state as u32);
            mix(mushroom.timer as u32);
            mix(mushroom.released as u32);
        }
        for fireball in self.fireballs.iter() {
            mix(fireball.x.to_bits());
            mix(fireball.y.to_bits());
            mix(fireball.timer as u32);
        }
        for cloud in self.rain.iter() {
            mix(cloud.start_x.to_bits());
            mix(cloud.start_y.to_bits());
            mix(cloud.timer as u32);
        }
        for gust in self.air_gusts.iter() {
            mix(gust.x.to_bits());
            mix(gust.timer as u32);
        }
        for pop in self.fire_pops.iter() {
            mix(pop.x.to_bits());
            mix(pop.timer as u32);
        }
        for spore in self.spores.iter() {
            mix(spore.x.to_bits());
            mix(spore.collected as u32);
        }
        for particle in self.particles.iter() {
            mix(particle.x.to_bits());
            mix(particle.y.to_bits());
            mix(particle.life as u32);
        }
        h
    }
}

fn make_enemies(stage: u8) -> Vec<Enemy> {
    let speed = match stage {
        1 => 0.75,
        2 => 1.0,
        _ => 1.25,
    };
    let mut enemies = vec![
        Enemy::new(600.0, 450.0, 750.0, -speed),
        Enemy::new(1800.0, 1600.0, 2000.0, speed),
        Enemy::new(2900.0, 2700.0, 3100.0, -speed),
    ];
    if stage >= 2 {
        enemies.push(Enemy::new(1050.0, 900.0, 1150.0, speed));
        enemies.push(Enemy::new(2250.0, 2000.0, 2380.0, -speed));
    }
    if stage >= 3 {
        enemies.push(Enemy::new(1650.0, 1500.0, 1750.0, -speed));
        enemies.push(Enemy::new(3200.0, 3100.0, 3300.0, speed));
    }
    enemies
}

fn make_under_enemies() -> Vec<Enemy> {
    vec![
        Enemy::new(700.0, 600.0, 900.0, 0.75),
        Enemy::new(1000.0, 950.0, 1100.0, -0.75),
    ]
}

fn make_mushrooms() -> Vec<Mushroom> {
    vec![
        Mushroom::new(420.0),
        Mushroom::new(880.0),
        Mushroom::new(1780.0),
        Mushroom::new(2650.0),
        Mushroom::new(3180.0),
    ]
}

fn make_spores() -> Vec<Spore> {
    [350.0, 980.0, 1450.0, 2050.0, 2820.0, 3150.0]
        .into_iter()
        .map(|x| Spore {
            x,
            y: GROUND_Y - 90.0,
            base_y: GROUND_Y - 90.0,
            phase: x * 0.013,
            collected: false,
        })
        .collect()
}

fn advance_enemies(enemies: &mut [Enemy]) {
    for enemy in enemies.iter_mut() {
        if enemy.defeat_timer > 0 {
            enemy.defeat_timer -= 1;
            if enemy.defeat_timer == 0 {
                enemy.alive = false;
            }
            continue;
        }
        if !enemy.alive {
            continue;
        }
        if enemy.stun > 0 {
            enemy.stun -= 1;
            continue;
        }
        enemy.x += enemy.vx;
        if enemy.x < enemy.min_x {
            enemy.x = enemy.min_x;
            enemy.vx = enemy.vx.abs();
        } else if enemy.x > enemy.max_x {
            enemy.x = enemy.max_x;
            enemy.vx = -enemy.vx.abs();
        }
        enemy.anim = enemy.anim.wrapping_add(1);
    }
}

fn surface_solids() -> Vec<Rect> {
    let mut solids = Vec::new();
    for (left, right) in GROUND_SEGMENTS {
        solids.push(Rect::new(left, GROUND_Y, right - left, 110.0));
    }
    for (x, y, w, h) in PLATFORMS {
        solids.push(Rect::new(x, y, w, h));
    }
    solids.push(Rect::new(PIPE_X, PIPE_Y, PIPE_W, PIPE_H));
    solids
}

fn underground_solids() -> Vec<Rect> {
    vec![
        Rect::new(UNDER_LEFT, UNDER_BOTTOM, UNDER_RIGHT - UNDER_LEFT, 110.0),
        Rect::new(UNDER_LEFT, 0.0, UNDER_RIGHT - UNDER_LEFT, UNDER_TOP),
        Rect::new(0.0, UNDER_TOP, UNDER_LEFT, UNDER_BOTTOM - UNDER_TOP),
        Rect::new(
            UNDER_RIGHT,
            UNDER_TOP,
            W as f32 - UNDER_RIGHT,
            UNDER_BOTTOM - UNDER_TOP,
        ),
        Rect::new(
            UNDER_PLATFORMS[0].0,
            UNDER_PLATFORMS[0].1,
            UNDER_PLATFORMS[0].2,
            UNDER_PLATFORMS[0].3,
        ),
        Rect::new(
            UNDER_PLATFORMS[1].0,
            UNDER_PLATFORMS[1].1,
            UNDER_PLATFORMS[1].2,
            UNDER_PLATFORMS[1].3,
        ),
    ]
}

static mut FB: Vec<u32> = Vec::new();
static mut SPRITES: Vec<Option<Sprite>> = Vec::new();
static mut STAGING: Vec<u8> = Vec::new();
static mut GAME: Option<Game> = None;

#[no_mangle]
pub extern "C" fn app_init(seed: u32) -> i32 {
    unsafe {
        FB = vec![0; W * H];
        STAGING = vec![0; STAGING_BYTES];
        SPRITES = (0..MAX_SPRITES).map(|_| None).collect();
        GAME = Some(Game::new(seed));
    }
    1
}

#[no_mangle]
pub extern "C" fn app_reset(seed: u32) {
    unsafe {
        let world = GAME.as_ref().map(|g| g.world).unwrap_or(0);
        let stage = GAME.as_ref().map(|g| g.stage).unwrap_or(1);
        GAME = Some(Game::new(seed));
        if let Some(g) = GAME.as_mut() {
            g.world = world;
            g.stage = stage;
            g.apply_stage();
        }
    }
}

#[no_mangle]
pub extern "C" fn app_set_stage(stage: i32) {
    unsafe {
        if let Some(g) = GAME.as_mut() {
            g.stage = stage.clamp(1, 3) as u8;
            g.apply_stage();
        }
    }
}

#[no_mangle]
pub extern "C" fn app_stage() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.stage as i32).unwrap_or(1) }
}

#[no_mangle]
pub extern "C" fn app_set_world(world: i32) {
    unsafe {
        if let Some(g) = GAME.as_mut() {
            g.world = world.clamp(0, 3) as u8;
        }
    }
}

#[no_mangle]
pub extern "C" fn app_world() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.world as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_area() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.area as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_charges() -> u32 {
    unsafe {
        GAME.as_ref()
            .map(|g| {
                (g.charges[0] as u32)
                    | ((g.charges[1] as u32) << 8)
                    | ((g.charges[2] as u32) << 16)
                    | ((g.charges[3] as u32) << 24)
            })
            .unwrap_or(0)
    }
}

#[no_mangle]
pub extern "C" fn app_tick(input: u32) -> u32 {
    unsafe { GAME.as_mut().map(|g| g.tick(input)).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_render() {
    unsafe {
        if let Some(g) = GAME.as_mut() {
            render(g);
        }
    }
}

#[no_mangle]
pub extern "C" fn app_framebuffer() -> *const u8 {
    unsafe { FB.as_ptr() as *const u8 }
}

#[no_mangle]
pub extern "C" fn app_width() -> i32 {
    W as i32
}

#[no_mangle]
pub extern "C" fn app_height() -> i32 {
    H as i32
}

#[no_mangle]
pub extern "C" fn app_state_hash() -> u32 {
    unsafe { GAME.as_ref().map(|g| g.state_hash()).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_fb_hash() -> u32 {
    fb_hash()
}

#[no_mangle]
pub extern "C" fn app_score() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.score as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_lives() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.lives).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_complete() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.complete as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_ticks() -> u32 {
    unsafe { GAME.as_ref().map(|g| g.ticks).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_player_x() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.player.x as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_player_y() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.player.y as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_fireball_count() -> i32 {
    unsafe { GAME.as_ref().map(|g| g.fireballs.len() as i32).unwrap_or(0) }
}

#[no_mangle]
pub extern "C" fn app_fireball_x() -> i32 {
    unsafe {
        GAME.as_ref()
            .and_then(|g| g.fireballs.first())
            .map(|f| f.x as i32)
            .unwrap_or(-1)
    }
}

#[no_mangle]
pub extern "C" fn app_fireball_y() -> i32 {
    unsafe {
        GAME.as_ref()
            .and_then(|g| g.fireballs.first())
            .map(|f| f.y as i32)
            .unwrap_or(-1)
    }
}

#[no_mangle]
pub extern "C" fn app_set_player_pos(x: i32, y: i32) {
    unsafe {
        if let Some(g) = GAME.as_mut() {
            g.player.x = x as f32;
            g.player.y = y as f32;
            g.player.vx = 0.0;
            g.player.vy = 0.0;
            g.player.on_ground = false;
            g.player.pounding = false;
        }
    }
}

#[no_mangle]
pub extern "C" fn app_sprite_staging_ptr() -> *mut u8 {
    unsafe { STAGING.as_mut_ptr() }
}

#[no_mangle]
pub extern "C" fn app_sprite_commit(slot: i32, w: i32, h: i32) -> i32 {
    if slot < 0 || slot as usize >= MAX_SPRITES || w <= 0 || h <= 0 {
        return 0;
    }
    let w = w as usize;
    let h = h as usize;
    if w > MAX_SPRITE_DIM || h > MAX_SPRITE_DIM {
        return 0;
    }
    let count = w * h;
    if count * 4 > STAGING_BYTES {
        return 0;
    }
    unsafe {
        let mut px = Vec::with_capacity(count);
        for i in 0..count {
            let p = STAGING.as_ptr().add(i * 4);
            px.push(u32::from_le_bytes([*p, *p.add(1), *p.add(2), *p.add(3)]));
        }
        SPRITES[slot as usize] = Some(Sprite { w, h, px });
    }
    1
}

#[no_mangle]
pub extern "C" fn app_sprite_count() -> i32 {
    unsafe { SPRITES.iter().filter(|s| s.is_some()).count() as i32 }
}

// ---------------------------------------------------------------------------
// Rendering
// ---------------------------------------------------------------------------

fn render(g: &mut Game) {
    let shake = if g.shake > 0 {
        ((g.ticks as f32 * 1.9).sin() * (10.0 * g.shake as f32 / 20.0)) as f32
    } else {
        0.0
    };
    let camera = g.camera + shake;

    if g.area == 0 {
        draw_sky();
        draw_clouds(camera);
        draw_hills(camera);
        draw_background_trees(camera);
        draw_pits(camera);
        draw_ground(camera);
        draw_platforms(camera);
        draw_pipe(g, camera);
        draw_goal(g, camera);
        draw_mushrooms(g, camera);
        draw_spores(g, camera);
        draw_enemies(g, camera);
        draw_player(g, camera);
        draw_foreground(camera);
        draw_rain(g, camera);
        draw_air_gusts(g, camera);
        draw_fireballs(g, camera);
        draw_fire_pops(g, camera);
        draw_particles(g, camera);
    } else {
        draw_underground(g);
    }
    draw_hud(g);
    draw_transition(g);
}

fn draw_pipe(g: &Game, camera: f32) {
    let x = (PIPE_X - camera) as i32;
    let y = PIPE_Y as i32;
    fill_rect(x + 7, y + 13, PIPE_W as i32 - 14, PIPE_H as i32 - 13, rgba(18, 23, 26, 255));
    fill_rect(x, y, PIPE_W as i32, 18, rgba(62, 72, 76, 255));
    fill_rect(x + 4, y + 30, PIPE_W as i32 - 8, 8, rgba(43, 52, 57, 255));
    fill_rect(x + 34, y + 34, 26, 26, rgba(149, 75, 38, 255));
    fill_rect(x + 46, y + 30, 3, 34, rgba(18, 23, 26, 255));
    fill_rect(x + 30, y + 46, 34, 3, rgba(18, 23, 26, 255));
    // Prompt marker when the player is standing on the pipe.
    if g.on_surface_pipe() {
        fill_rect(x + 38, y - 18, 20, 8, rgba(255, 212, 90, 255));
    }
}

fn draw_underground(g: &Game) {
    fill_rect(0, 0, W as i32, H as i32, rgba(34, 24, 19, 255));
    fill_rect(
        UNDER_LEFT as i32,
        UNDER_TOP as i32,
        (UNDER_RIGHT - UNDER_LEFT) as i32,
        (UNDER_BOTTOM - UNDER_TOP) as i32,
        rgba(68, 47, 34, 255),
    );
    fill_rect(
        UNDER_LEFT as i32,
        UNDER_BOTTOM as i32,
        (UNDER_RIGHT - UNDER_LEFT) as i32,
        110,
        DIRT,
    );
    fill_rect(
        UNDER_LEFT as i32,
        UNDER_BOTTOM as i32,
        (UNDER_RIGHT - UNDER_LEFT) as i32,
        14,
        GROUND,
    );
    for (x, y, w, h) in UNDER_PLATFORMS {
        fill_rect(x as i32, y as i32, w as i32, h as i32, PLATFORM);
        fill_rect(x as i32, y as i32, w as i32, 6, GROUND);
    }
    draw_mushrooms(g, 0.0);
    draw_enemy_slice(&g.under_enemies, 0.0);
    // Ceiling entry pipe and right-wall exit pipe.
    fill_rect(140, UNDER_TOP as i32, 95, 70, rgba(43, 52, 57, 255));
    fill_rect(134, UNDER_TOP as i32, 107, 16, rgba(62, 72, 76, 255));
    fill_rect(WALL_PIPE_X as i32, 532, WALL_PIPE_W as i32, 78, rgba(43, 52, 57, 255));
    fill_rect(WALL_PIPE_X as i32, 526, WALL_PIPE_W as i32, 14, rgba(62, 72, 76, 255));
    fill_rect(1172, 558, 20, 20, rgba(149, 75, 38, 255));
    draw_player(g, 0.0);
}

fn draw_hud(g: &Game) {
    let panel = rgba(8, 20, 14, 255);
    fill_rect_alpha(14, 12, 640, 64, panel, 185);
    let header = format!(
        "SPORES {}  LIVES {}  {} {}  {}",
        g.score,
        g.lives,
        world_name(g.world),
        g.stage,
        area_name(g.area)
    );
    draw_text(&header, 28, 18, 1, rgba(234, 246, 239, 255));
    let elements = format!(
        "E{} W{} A{} F{}   TIME {}",
        g.charges[0],
        g.charges[1],
        g.charges[2],
        g.charges[3],
        format_time(g.ticks)
    );
    draw_text(&elements, 28, 44, 1, rgba(184, 216, 198, 255));

    let badge = "RUST/WASM HOST-FED";
    let badge_w = text_width(badge, 1);
    draw_text(
        badge,
        W as i32 - 24 - badge_w,
        18,
        1,
        rgba(255, 212, 90, 255),
    );

    if g.complete {
        fill_rect_alpha(0, 0, W as i32, H as i32, rgba(0, 0, 0, 255), 150);
        draw_text_centered(
            "BALANCE RESTORED",
            (H / 2 - 92) as i32,
            3,
            rgba(255, 212, 90, 255),
        );
        let sub = format!("{} {} LEVEL", world_name(g.world), g.stage);
        draw_text_centered(&sub, (H / 2 + 10) as i32, 1, rgba(234, 246, 239, 255));
        let stats = format!("SPORES {}   TIME {}", g.score, format_time(g.ticks));
        draw_text_centered(&stats, (H / 2 + 36) as i32, 1, rgba(184, 216, 198, 255));
        draw_text_centered(
            "ENTER NEXT WORLD    R REPLAY",
            (H / 2 + 64) as i32,
            1,
            rgba(184, 216, 198, 255),
        );
    }
}

fn draw_text(text: &str, x: i32, y: i32, scale: i32, tint: u32) {
    let mut cursor = x;
    for ch in text.chars() {
        let code = ch as u32;
        if code < 32 || code > 127 {
            cursor += FONT_ADVANCE * scale;
            continue;
        }
        let index = (code - 32) as i32;
        let sx = (index % FONT_COLS) * FONT_CELL_W;
        let sy = (index / FONT_COLS) * FONT_CELL_H;
        blit_glyph(sx, sy, cursor, y, scale, tint);
        cursor += FONT_ADVANCE * scale;
    }
}

fn draw_text_centered(text: &str, y: i32, scale: i32, tint: u32) {
    let width = text_width(text, scale);
    draw_text(text, (W as i32 - width) / 2, y, scale, tint);
}

fn text_width(text: &str, scale: i32) -> i32 {
    text.chars().count() as i32 * FONT_ADVANCE * scale
}

fn format_time(ticks: u32) -> String {
    let seconds = ticks / 60;
    format!("{}:{:02}", seconds / 60, seconds % 60)
}

fn blit_glyph(sx: i32, sy: i32, dx: i32, dy: i32, scale: i32, tint: u32) {
    unsafe {
        let Some(sprite) = SPRITES.get(S_FONT).and_then(|s| s.as_ref()) else {
            return;
        };
        let tr = tint & 0xff;
        let tg = (tint >> 8) & 0xff;
        let tb = (tint >> 16) & 0xff;
        for row in 0..FONT_CELL_H {
            for col in 0..FONT_CELL_W {
                let src_x = sx + col;
                let src_y = sy + row;
                if src_x < 0 || src_y < 0 || src_x >= sprite.w as i32 || src_y >= sprite.h as i32 {
                    continue;
                }
                let src = sprite.px[src_y as usize * sprite.w + src_x as usize];
                let a = (src >> 24) & 0xff;
                if a == 0 {
                    continue;
                }
                let color = (a << 24) | (tb << 16) | (tg << 8) | tr;
                for oy in 0..scale {
                    for ox in 0..scale {
                        let px = dx + col * scale + ox;
                        let py = dy + row * scale + oy;
                        if px < 0 || py < 0 || px >= W as i32 || py >= H as i32 {
                            continue;
                        }
                        let index = py as usize * W + px as usize;
                        FB[index] = blend(FB[index], color, a);
                    }
                }
            }
        }
    }
}

fn world_name(world: u8) -> &'static str {
    match world {
        1 => "WATER",
        2 => "AIR",
        3 => "FIRE",
        _ => "EARTH",
    }
}

fn area_name(area: u8) -> &'static str {
    if area == 0 {
        "SURFACE"
    } else {
        "UNDERGROUND"
    }
}

fn draw_transition(g: &Game) {
    if g.transition <= 0 {
        return;
    }
    let half = (TRANSITION_FRAMES / 2).max(1);
    let alpha = if g.transition > half {
        (TRANSITION_FRAMES - g.transition) * 255 / half
    } else {
        g.transition * 255 / half
    };
    fill_overlay(alpha as u32);
}

fn draw_sky() {
    unsafe {
        for y in 0..H {
            let t = y as f32 / (H - 1) as f32;
            let r = lerp_u8(SKY_TOP.0, SKY_BOTTOM.0, t);
            let g = lerp_u8(SKY_TOP.1, SKY_BOTTOM.1, t);
            let b = lerp_u8(SKY_TOP.2, SKY_BOTTOM.2, t);
            let color = rgba(r, g, b, 255);
            let row = y * W;
            FB[row..row + W].fill(color);
        }
    }
}

fn draw_clouds(camera: f32) {
    let clouds = [
        (100.0, 70.0),
        (620.0, 120.0),
        (1150.0, 50.0),
        (1650.0, 90.0),
        (2250.0, 140.0),
        (2900.0, 70.0),
    ];
    for (x, y) in clouds {
        blit(S_CLOUD, (x - camera * 0.2) as i32, y as i32, false, 255);
    }
}

fn draw_hills(camera: f32) {
    let hills = [
        (0.0, 290.0),
        (560.0, 310.0),
        (1150.0, 280.0),
        (1750.0, 295.0),
        (2350.0, 305.0),
        (3000.0, 285.0),
    ];
    for (x, y) in hills {
        blit(S_HILL, (x - camera * 0.35) as i32, y as i32, false, 255);
    }
}

fn draw_background_trees(camera: f32) {
    let trees = [
        (150.0, 430.0),
        (780.0, 430.0),
        (1450.0, 430.0),
        (2100.0, 430.0),
        (2800.0, 430.0),
        (3350.0, 430.0),
    ];
    for (x, y) in trees {
        blit(S_TREE_BG, (x - camera * 0.7) as i32, y as i32, false, 255);
    }
}

fn draw_pits(camera: f32) {
    for (left, right) in GAPS {
        fill_rect(
            (left - camera) as i32,
            GROUND_Y as i32,
            (right - left) as i32,
            110,
            PIT,
        );
    }
}

fn draw_ground(camera: f32) {
    for (left, right) in GROUND_SEGMENTS {
        let sx = (left - camera) as i32;
        let ex = (right - camera) as i32;
        fill_rect(sx, GROUND_Y as i32, ex - sx, 110, DIRT);
        fill_rect(sx, GROUND_Y as i32, ex - sx, 16, GROUND);
        let mut wx = left;
        while wx < right {
            blit_clip(
                S_GRASS,
                (wx - camera) as i32,
                GROUND_Y as i32,
                false,
                255,
                sx.max(0),
                0,
                ex.min(W as i32),
                H as i32,
            );
            wx += 550.0;
        }
    }
}

fn draw_platforms(camera: f32) {
    for (x, y, w, h) in PLATFORMS {
        fill_rect((x - camera) as i32, y as i32, w as i32, h as i32, PLATFORM);
        fill_rect((x - camera) as i32, y as i32, w as i32, 6, GROUND);
    }
}

fn draw_goal(g: &Game, camera: f32) {
    let x = (GOAL_X - camera) as i32;
    let y = GOAL_Y as i32;
    let progress = if g.complete {
        1.0 - g.restore_timer as f32 / RESTORE_FRAMES as f32
    } else {
        0.0
    };
    let refinery_alpha = if g.complete {
        ((1.0 - progress) * 255.0) as u32
    } else {
        255
    };
    let tree_alpha = (progress * 255.0) as u32;
    let sink = (progress * 90.0) as i32;
    if refinery_alpha > 0 {
        blit(S_REFINERY, x, y + sink, false, refinery_alpha);
    }
    if tree_alpha > 0 {
        blit(S_GOAL, x, y, false, tree_alpha);
    }
}

fn draw_mushrooms(g: &Game, camera: f32) {
    for mushroom in g.mushrooms.iter() {
        match mushroom.state {
            0 => blit(
                S_DEAD,
                (mushroom.x - camera) as i32,
                (mushroom.y - 34.0) as i32,
                false,
                255,
            ),
            1 => {
                let growth = (mushroom.timer as f32 / 48.0).min(1.0);
                let eased = 1.0 - (1.0 - growth).powi(3);
                let wobble = (growth * std::f32::consts::PI).sin() * 0.08;
                let scale_x = 0.18 + 0.82 * eased + wobble;
                let scale_y = 0.12 + 0.88 * eased;
                let dw = (54.0 * scale_x).max(1.0);
                let dh = (48.0 * scale_y).max(1.0);
                blit_scaled(
                    S_BABY,
                    (mushroom.x - camera - dw * 0.5) as i32,
                    (mushroom.y + 5.0 - dh) as i32,
                    dw as i32,
                    dh as i32,
                    false,
                    255,
                );
            }
            _ => {}
        }
    }
}

fn draw_spores(g: &Game, camera: f32) {
    for spore in g.spores.iter() {
        if spore.collected {
            continue;
        }
        blit(
            S_SPORE,
            (spore.x - 11.0 - camera) as i32,
            (spore.y - 11.0) as i32,
            false,
            255,
        );
    }
}

fn draw_enemies(g: &Game, camera: f32) {
    draw_enemy_slice(&g.enemies, camera);
}

fn draw_enemy_slice(enemies: &[Enemy], camera: f32) {
    for enemy in enemies.iter() {
        if !enemy.alive {
            continue;
        }
        let frame = (enemy.anim / 8) % 3;
        let slot = match frame {
            0 => S_ENEMY0,
            1 => S_ENEMY1,
            _ => S_ENEMY2,
        };
        let center_x = enemy.x + ENEMY_W * 0.5 - camera;
        let bottom = enemy.y + ENEMY_H + 8.0;
        let alpha = if enemy.stun > 0 { 150 } else { 255 };
        if enemy.defeat_timer > 0 {
            let progress = 1.0 - enemy.defeat_timer as f32 / 28.0;
            let squash = (enemy.defeat_timer as f32 / 28.0).max(0.55);
            let dw = 72.0 * (1.1 - progress * 0.1);
            let dh = 72.0 * squash;
            blit_scaled(
                slot,
                (center_x - dw * 0.5) as i32,
                (bottom - dh) as i32,
                dw as i32,
                dh as i32,
                enemy.vx < 0.0,
                alpha,
            );
            ring(
                center_x as i32,
                bottom as i32,
                (8.0 + progress * 18.0) as i32,
                2,
                rgba(255, 220, 90, 255),
                ((1.0 - progress) * 220.0) as u32,
            );
        } else {
            blit(
                slot,
                (center_x - 36.0) as i32,
                (enemy.y + ENEMY_H * 0.5 - 36.0) as i32,
                enemy.vx < 0.0,
                alpha,
            );
        }
        if enemy.stun > 0 {
            for i in 0..3 {
                let angle = 0.6 * i as f32 + (enemy.stun as f32 * 0.02);
                fill_circle(
                    (center_x + angle.cos() * 20.0) as i32,
                    (enemy.y - 4.0 + angle.sin() * 5.0) as i32,
                    4,
                    rgba(255, 230, 86, 255),
                    255,
                );
            }
        }
    }
}

fn draw_rain(g: &Game, camera: f32) {
    for cloud in g.rain.iter() {
        let (cx, cy) = cloud.current_pos();
        let scale = cloud.scale();
        let fade = (cloud.timer as f32 / 34.0)
            .min(1.0)
            .min(cloud.progress() * cloud.duration as f32 / 18.0)
            .max(0.0);
        let width = (RAIN_CLOUD_WIDTH * scale) as i32;
        let height = (width as f32 * 0.5) as i32;
        blit_scaled_center(
            S_CLOUD,
            (cx - camera) as i32,
            cy as i32,
            width,
            height,
            (230.0 * fade) as u32,
        );

        let rain_alpha = (220.0 * fade * scale) as u32;
        if rain_alpha == 0 {
            continue;
        }
        let rain_top = cy + 30.0 * scale;
        let rain_bottom = cloud.rain_bottom;
        if rain_bottom <= rain_top {
            continue;
        }
        let rain_width = RAIN_AREA_WIDTH * scale;
        let drop_count = 12 + cloud.level * 4;
        for i in 0..drop_count {
            let column = (i as f32 + 0.5) / drop_count as f32;
            let base_x = cx - rain_width * 0.5 + rain_width * column;
            let span = (rain_bottom - rain_top).max(1.0);
            let phase = ((cloud.duration - cloud.timer) as f32
                * (3.4 + (i % 4) as f32 * 0.33)
                + i as f32 * 31.0)
                % span;
            let drop_y = rain_top + phase;
            let sway = (((cloud.duration - cloud.timer) as f32 + i as f32 * 13.0) * 0.12).sin()
                * (3.0 + cloud.level as f32);
            let size = 3 + cloud.level + (i % 3) as i32;
            fill_rect_alpha(
                (base_x + sway - camera) as i32,
                drop_y as i32,
                2 + size / 2,
                6 + size,
                RAIN_DROP,
                rain_alpha,
            );
        }
    }
}

fn draw_air_gusts(g: &Game, camera: f32) {
    for gust in g.air_gusts.iter() {
        let progress = 1.0 - gust.timer as f32 / gust.duration as f32;
        let growth = 0.5 + progress * 0.5;
        let fade = (1.0 - progress).max(0.0);
        let height = (78.0 * 2.48 * growth) as i32;
        let sway = (g.ticks as f32 * 0.12 + progress * 4.0).sin() * 10.0;
        blit_scaled_center(
            S_TORNADO,
            (gust.x + sway - camera) as i32,
            (gust.y - 92.0) as i32,
            height,
            height,
            (255.0 * fade * 0.9) as u32,
        );
    }
}

fn draw_fireballs(g: &Game, camera: f32) {
    for fireball in g.fireballs.iter() {
        let x = (fireball.x - camera) as i32;
        let y = fireball.y as i32;
        let pulse = 1.0 + (g.ticks as f32 * 0.16).sin() * 0.08;
        let radius = 9.0 * pulse;
        fill_circle(x, y, 22, FIRE_CORE, 60);
        fill_circle(x, y, radius as i32, FIRE_CORE, 190);
        fill_circle(x - 2, y - 2, (radius * 0.58) as i32, FIRE_HOT, 160);
        for i in 0..2 {
            let angle = g.ticks as f32 * 0.12 + i as f32 * std::f32::consts::PI;
            fill_circle(
                (x as f32 - angle.cos() * (radius + 7.0)) as i32,
                (y as f32 - angle.sin() * radius * 0.5) as i32,
                3,
                FIRE_CORE,
                110,
            );
        }
    }
}

fn draw_fire_pops(g: &Game, camera: f32) {
    for pop in g.fire_pops.iter() {
        let progress = 1.0 - pop.timer as f32 / pop.duration as f32;
        let alpha = (210.0 * pop.timer as f32 / pop.duration as f32) as u32;
        let x = (pop.x - camera) as i32;
        let y = pop.y as i32;
        let radius = (7.0 + progress * 26.0) as i32;
        ring(x, y, radius, 4, FIRE_CORE, alpha);
        fill_circle(x, y, (radius as f32 * 0.38).max(2.0) as i32, FIRE_HOT, alpha * 65 / 100);
    }
}

fn draw_particles(g: &Game, camera: f32) {
    for particle in g.particles.iter() {
        let alpha = (255 * particle.life / 40).clamp(0, 255) as u32;
        fill_rect_alpha(
            (particle.x - camera) as i32 - 2,
            particle.y as i32 - 2,
            4,
            4,
            particle.color,
            alpha,
        );
    }
}

fn draw_player(g: &Game, camera: f32) {    let p = &g.player;
    let slot = if !p.on_ground {
        S_HERO_JUMP
    } else if p.vx.abs() > 0.5 {
        if (g.ticks / 6) % 2 == 0 {
            S_HERO_RUN1
        } else {
            S_HERO_RUN2
        }
    } else {
        S_HERO_IDLE
    };
    let alpha = if p.invincible > 0 && (g.ticks / 6) % 2 == 0 {
        110
    } else {
        255
    };
    let x = (p.x + PLAYER_W * 0.5 - 80.0 - camera) as i32;
    let y = (p.y + PLAYER_H - 160.0) as i32;
    blit(slot, x, y, p.facing < 0, alpha);
}

fn draw_foreground(camera: f32) {
    let bushes = [
        (250.0, 492.0),
        (980.0, 492.0),
        (1720.0, 492.0),
        (2200.0, 492.0),
        (2900.0, 492.0),
        (3320.0, 492.0),
    ];
    for (x, y) in bushes {
        blit(S_BUSH, (x - camera) as i32, y as i32, false, 255);
    }
    let tufts = [
        (110.0, 562.0),
        (560.0, 562.0),
        (1240.0, 562.0),
        (1880.0, 562.0),
        (2300.0, 562.0),
        (3000.0, 562.0),
        (3440.0, 562.0),
    ];
    for (x, y) in tufts {
        blit(S_TUFT, (x - camera) as i32, y as i32, false, 255);
    }
}

// ---------------------------------------------------------------------------
// Primitives
// ---------------------------------------------------------------------------

fn lerp_u8(a: u8, b: u8, t: f32) -> u8 {
    (a as f32 + (b as f32 - a as f32) * t)
        .round()
        .clamp(0.0, 255.0) as u8
}

fn fill_rect(x: i32, y: i32, w: i32, h: i32, color: u32) {
    if w <= 0 || h <= 0 {
        return;
    }
    let x0 = x.max(0);
    let y0 = y.max(0);
    let x1 = (x + w).min(W as i32);
    let y1 = (y + h).min(H as i32);
    if x0 >= x1 || y0 >= y1 {
        return;
    }
    unsafe {
        for row in y0..y1 {
            let base = row as usize * W;
            FB[base + x0 as usize..base + x1 as usize].fill(color);
        }
    }
}

fn fill_overlay(alpha: u32) {
    if alpha == 0 {
        return;
    }
    unsafe {
        for pixel in FB.iter_mut() {
            *pixel = blend(*pixel, 0xff00_0000, alpha.min(255));
        }
    }
}

fn fill_rect_alpha(x: i32, y: i32, w: i32, h: i32, color: u32, alpha: u32) {
    if w <= 0 || h <= 0 || alpha == 0 {
        return;
    }
    let x0 = x.max(0);
    let y0 = y.max(0);
    let x1 = (x + w).min(W as i32);
    let y1 = (y + h).min(H as i32);
    if x0 >= x1 || y0 >= y1 {
        return;
    }
    let alpha = alpha.min(255);
    unsafe {
        for row in y0..y1 {
            let base = row as usize * W;
            for col in x0..x1 {
                let index = base + col as usize;
                FB[index] = blend(FB[index], color, alpha);
            }
        }
    }
}

fn blit(slot: usize, x: i32, y: i32, flip: bool, alpha: u32) {
    blit_clip(slot, x, y, flip, alpha, 0, 0, W as i32, H as i32);
}

fn blit_scaled(slot: usize, x: i32, y: i32, dw: i32, dh: i32, flip: bool, alpha: u32) {
    if dw <= 0 || dh <= 0 {
        return;
    }
    unsafe {
        let Some(sprite) = SPRITES.get(slot).and_then(|s| s.as_ref()) else {
            return;
        };
        let sw = sprite.w as i32;
        let sh = sprite.h as i32;
        let x0 = x.max(0);
        let y0 = y.max(0);
        let x1 = (x + dw).min(W as i32);
        let y1 = (y + dh).min(H as i32);
        if x0 >= x1 || y0 >= y1 {
            return;
        }
        let global_alpha = alpha.min(255);
        for row in y0..y1 {
            let sy = (((row - y) as i64 * sh as i64) / dh as i64).clamp(0, sh as i64 - 1) as usize;
            let dst_base = row as usize * W;
            for col in x0..x1 {
                let mut sx = (((col - x) as i64 * sw as i64) / dw as i64)
                    .clamp(0, sw as i64 - 1) as usize;
                if flip {
                    sx = sw as usize - 1 - sx;
                }
                let src = sprite.px[sy * sprite.w + sx];
                let src_a = ((src >> 24) & 0xff) * global_alpha / 255;
                if src_a == 0 {
                    continue;
                }
                let index = dst_base + col as usize;
                if src_a == 255 {
                    FB[index] = src;
                } else {
                    FB[index] = blend(FB[index], src, src_a);
                }
            }
        }
    }
}

fn blit_scaled_center(slot: usize, cx: i32, cy: i32, dw: i32, dh: i32, alpha: u32) {
    blit_scaled(slot, cx - dw / 2, cy - dh / 2, dw, dh, false, alpha);
}

fn fill_circle(cx: i32, cy: i32, radius: i32, color: u32, alpha: u32) {
    if radius <= 0 || alpha == 0 {
        return;
    }
    let r2 = radius * radius;
    unsafe {
        for y in (cy - radius).max(0)..=(cy + radius).min(H as i32 - 1) {
            let dy = y - cy;
            for x in (cx - radius).max(0)..=(cx + radius).min(W as i32 - 1) {
                let dx = x - cx;
                if dx * dx + dy * dy <= r2 {
                    let index = y as usize * W + x as usize;
                    FB[index] = blend(FB[index], color, alpha.min(255));
                }
            }
        }
    }
}

fn ring(cx: i32, cy: i32, radius: i32, thickness: i32, color: u32, alpha: u32) {
    if radius <= 0 || thickness <= 0 || alpha == 0 {
        return;
    }
    let inner = (radius - thickness).max(0);
    let r2 = radius * radius;
    let i2 = inner * inner;
    unsafe {
        for y in (cy - radius).max(0)..=(cy + radius).min(H as i32 - 1) {
            let dy = y - cy;
            for x in (cx - radius).max(0)..=(cx + radius).min(W as i32 - 1) {
                let dx = x - cx;
                let dist = dx * dx + dy * dy;
                if dist <= r2 && dist >= i2 {
                    let index = y as usize * W + x as usize;
                    FB[index] = blend(FB[index], color, alpha.min(255));
                }
            }
        }
    }
}

fn blit_clip(
    slot: usize,
    x: i32,
    y: i32,
    flip: bool,
    alpha: u32,
    cx0: i32,
    cy0: i32,
    cx1: i32,
    cy1: i32,
) {
    unsafe {
        let Some(sprite) = SPRITES.get(slot).and_then(|s| s.as_ref()) else {
            return;
        };
        let sw = sprite.w as i32;
        let sh = sprite.h as i32;
        let clip_x0 = cx0.max(0);
        let clip_y0 = cy0.max(0);
        let clip_x1 = cx1.min(W as i32);
        let clip_y1 = cy1.min(H as i32);
        let x0 = x.max(clip_x0);
        let y0 = y.max(clip_y0);
        let x1 = (x + sw).min(clip_x1);
        let y1 = (y + sh).min(clip_y1);
        if x0 >= x1 || y0 >= y1 {
            return;
        }
        let global_alpha = alpha.min(255);
        for row in y0..y1 {
            let src_y = (row - y) as usize;
            let dst_base = row as usize * W;
            for col in x0..x1 {
                let src_x = if flip {
                    (sw - 1 - (col - x)) as usize
                } else {
                    (col - x) as usize
                };
                let src = sprite.px[src_y * sprite.w + src_x];
                let src_a = ((src >> 24) & 0xff) * global_alpha / 255;
                if src_a == 0 {
                    continue;
                }
                let dst_index = dst_base + col as usize;
                if src_a == 255 {
                    FB[dst_index] = src;
                } else {
                    FB[dst_index] = blend(FB[dst_index], src, src_a);
                }
            }
        }
    }
}

#[inline]
fn blend(dst: u32, src: u32, alpha: u32) -> u32 {
    let inv = 255 - alpha;
    let r = (((src & 0xff) * alpha + (dst & 0xff) * inv + 127) / 255) & 0xff;
    let g = ((((src >> 8) & 0xff) * alpha + ((dst >> 8) & 0xff) * inv + 127) / 255) & 0xff;
    let b = ((((src >> 16) & 0xff) * alpha + ((dst >> 16) & 0xff) * inv + 127) / 255) & 0xff;
    0xff00_0000 | (b << 16) | (g << 8) | r
}

fn fb_hash() -> u32 {
    let mut h: u32 = 0x811c_9dc5;
    unsafe {
        for word in FB.iter() {
            for byte in word.to_le_bytes() {
                h ^= byte as u32;
                h = h.wrapping_mul(0x0100_0193);
            }
        }
    }
    h
}

/// Replay a recorded trace natively. Used by `examples/replay.rs` to prove that
/// the wasm build and a native build produce the same state hash.
pub fn replay_hash(seed: u32, world: u8, stage: u8, inputs: &[u32]) -> u32 {
    let mut game = Game::new(seed);
    game.world = world.min(3);
    game.stage = stage.clamp(1, 3);
    game.apply_stage();
    for input in inputs {
        game.tick(*input);
    }
    game.state_hash()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(ticks: u32) -> u32 {
        let mut game = Game::new(0xC0FFEE);
        for t in 0..ticks {
            let mut input = INPUT_RIGHT;
            if t % 40 == 0 {
                input |= INPUT_JUMP_PRESSED;
            }
            game.tick(input);
        }
        game.state_hash()
    }

    #[test]
    fn deterministic_tick_sequence() {
        assert_eq!(run(900), run(900));
    }

    #[test]
    fn tiers_add_enemies() {
        assert_eq!(make_enemies(1).len(), 3);
        assert_eq!(make_enemies(2).len(), 5);
        assert_eq!(make_enemies(3).len(), 7);
    }

    #[test]
    fn surface_pipe_transitions_to_underground_and_back() {
        let mut game = Game::new(7);
        game.player.x = PIPE_X + PIPE_W * 0.5 - PLAYER_W * 0.5;
        game.player.y = PIPE_Y - PLAYER_H;
        game.player.on_ground = true;
        game.tick(INPUT_DOWN_PRESSED);
        for _ in 0..TRANSITION_FRAMES {
            game.tick(0);
        }
        assert_eq!(game.area, 1);
        assert_eq!(game.player.x, UNDER_SPAWN_X);

        game.player.x = WALL_PIPE_X - PLAYER_W + 8.0;
        game.player.y = UNDER_BOTTOM - PLAYER_H;
        game.player.on_ground = true;
        game.tick(0);
        for _ in 0..TRANSITION_FRAMES {
            game.tick(0);
        }
        assert_eq!(game.area, 0);
    }

    #[test]
    fn stage_difficulty_changes_enemy_speed() {
        let easy = make_enemies(1);
        let hard = make_enemies(3);
        assert!(hard[0].vx.abs() > easy[0].vx.abs());
    }
}
