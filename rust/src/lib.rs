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
const LEVEL_W: f32 = 2400.0;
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
const S_GOAL: usize = 10;
const S_GRASS: usize = 11;
const S_HILL: usize = 12;
const S_CLOUD: usize = 13;
const S_TREE_BG: usize = 14;
const S_BUSH: usize = 15;
const S_TUFT: usize = 16;

const SND_JUMP: u32 = 1 << 0;
const SND_SPORE: u32 = 1 << 1;
const SND_ENEMY: u32 = 1 << 2;
const SND_COMPLETE: u32 = 1 << 3;
const SND_HURT: u32 = 1 << 4;
const SND_FIRE: u32 = 1 << 5;
const SND_RAIN: u32 = 1 << 6;
const SND_POUND: u32 = 1 << 7;

const INPUT_LEFT: u32 = 1 << 0;
const INPUT_RIGHT: u32 = 1 << 1;
const INPUT_JUMP_HELD: u32 = 1 << 2;
const INPUT_JUMP_PRESSED: u32 = 1 << 3;
const INPUT_DOWN_PRESSED: u32 = 1 << 4;
const INPUT_UP_PRESSED: u32 = 1 << 5;
const INPUT_FIRE_PRESSED: u32 = 1 << 6;

const GROUND_SEGMENTS: [(f32, f32); 2] = [(0.0, 1200.0), (1350.0, LEVEL_W)];
const GAPS: [(f32, f32); 1] = [(1200.0, 1350.0)];
const PLATFORMS: [(f32, f32, f32, f32); 4] = [
    (300.0, 470.0, 120.0, 24.0),
    (700.0, 360.0, 210.0, 24.0),
    (880.0, 470.0, 135.0, 24.0),
    (1600.0, 400.0, 180.0, 24.0),
];
const GOAL_X: f32 = 2100.0;
const GOAL_Y: f32 = GROUND_Y - 360.0;
const GOAL_W: f32 = 270.0;
const GOAL_H: f32 = 360.0;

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
const CLOUD_DARK: u32 = rgba(120, 132, 148, 255);
const CLOUD_LIGHT: u32 = rgba(210, 220, 232, 255);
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
    squash: i32,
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
            squash: 0,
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

struct RainCloud {
    x: f32,
    y: f32,
    timer: i32,
}

struct Game {
    player: Player,
    enemies: Vec<Enemy>,
    mushrooms: Vec<Mushroom>,
    fireballs: Vec<Fireball>,
    rain: Vec<RainCloud>,
    score: u32,
    lives: i32,
    ticks: u32,
    complete: bool,
    camera: f32,
    shake: i32,
    sounds: u32,
    seed: u32,
    world: u8,
    charges: [u8; 4],
    cooldowns: [i32; 4],
}

impl Game {
    fn new(seed: u32) -> Self {
        Self {
            player: Player::new(),
            enemies: make_enemies(),
            mushrooms: make_mushrooms(),
            fireballs: Vec::new(),
            rain: Vec::new(),
            score: 0,
            lives: 5,
            ticks: 0,
            complete: false,
            camera: 0.0,
            shake: 0,
            sounds: 0,
            seed,
            world: 0,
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
            return 0;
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
        }

        if down_pressed && !self.player.on_ground && !self.player.pounding && self.use_charge(0) {
            self.player.pounding = true;
            self.player.vy = POUND_SPEED;
            self.player.vx *= 0.35;
            self.player.can_glide = false;
            self.sounds |= SND_POUND;
        }

        if up_pressed && self.use_charge(1) {
            self.rain.push(RainCloud {
                x: self.player.x + PLAYER_W * 0.5,
                y: self.player.y - 120.0,
                timer: 180,
            });
            self.sounds |= SND_RAIN;
        }

        if fire_pressed && self.use_charge(3) {
            self.fireballs.push(Fireball {
                x: self.player.x + PLAYER_W * 0.5,
                y: self.player.y + PLAYER_H * 0.4,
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

        let solids = solid_rects();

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
        self.player.x = self.player.x.clamp(0.0, LEVEL_W - PLAYER_W);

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
            }
        }

        for enemy in self.enemies.iter_mut() {
            if !enemy.alive {
                if enemy.squash > 0 {
                    enemy.squash -= 1;
                }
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

        let player_rect = self.player.rect();
        let mut lost_life = false;
        for enemy in self.enemies.iter_mut() {
            if !enemy.alive {
                continue;
            }
            if player_rect.intersects(&enemy.rect()) {
                if self.player.vy > 0.0 && prev_bottom <= enemy.y + 10.0 {
                    enemy.alive = false;
                    enemy.squash = 24;
                    self.player.vy = JUMP_SPEED * 0.55;
                    self.sounds |= SND_ENEMY;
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
                    }
                }
                1 => {
                    mushroom.timer += 1;
                    if mushroom.timer >= 34 && !mushroom.released {
                        mushroom.released = true;
                        self.score += 2 + ((mushroom.x as i32).max(0) / 7 % 2) as u32;
                        self.sounds |= SND_SPORE;
                    }
                }
                _ => {}
            }
        }

        for fireball in self.fireballs.iter_mut() {
            if fireball.timer <= 0 {
                continue;
            }
            fireball.x += fireball.vx;
            fireball.timer -= 1;
            let rect = Rect::new(fireball.x - 9.0, fireball.y - 9.0, 18.0, 18.0);
            for enemy in self.enemies.iter_mut() {
                if enemy.alive && rect.intersects(&enemy.rect()) {
                    enemy.alive = false;
                    enemy.squash = 24;
                    fireball.timer = 0;
                    self.sounds |= SND_ENEMY;
                }
            }
            if fireball.x < -40.0 || fireball.x > LEVEL_W + 40.0 {
                fireball.timer = 0;
            }
        }
        self.fireballs.retain(|f| f.timer > 0);

        for cloud in self.rain.iter_mut() {
            if cloud.timer > 0 {
                cloud.timer -= 1;
            }
            if cloud.timer % 20 == 0 {
                for mushroom in self.mushrooms.iter_mut() {
                    if mushroom.state == 1
                        && !mushroom.released
                        && (mushroom.x - cloud.x).abs() < 96.0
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

        if self.player.y > 820.0 {
            self.lives -= 1;
            self.sounds |= SND_HURT;
            if self.lives <= 0 {
                self.full_reset();
                return self.sounds;
            }
            self.respawn_player();
        }

        let goal = Rect::new(GOAL_X, GOAL_Y, GOAL_W, GOAL_H);
        if !self.complete && self.player.rect().intersects(&goal) {
            self.complete = true;
            self.sounds |= SND_COMPLETE;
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

        let target_camera = (self.player.x + PLAYER_W * 0.5 - W as f32 * 0.5)
            .clamp(0.0, LEVEL_W - W as f32);
        self.camera += (target_camera - self.camera) * 0.15;

        self.sounds
    }

    fn use_charge(&mut self, index: usize) -> bool {
        if self.charges[index] == 0 {
            return false;
        }
        self.charges[index] -= 1;
        self.cooldowns[index] = ABILITY_COOLDOWN;
        true
    }

    fn stun_nearby(&mut self) {
        let center = self.player.x + PLAYER_W * 0.5;
        for enemy in self.enemies.iter_mut() {
            if enemy.alive && (enemy.x - center).abs() < 280.0 {
                enemy.stun = 120;
            }
        }
    }

    fn respawn_player(&mut self) {
        self.player = Player::new();
        self.player.invincible = 90;
        self.player.double_jump_available = true;
        self.camera = 0.0;
        self.fireballs.clear();
        self.rain.clear();
    }

    fn full_reset(&mut self) {
        let seed = self.seed;
        let world = self.world;
        *self = Game::new(seed);
        self.world = world;
    }

    fn state_hash(&self) -> u32 {
        let mut h: u32 = 0x811c_9dc5;
        let mut mix = |value: u32| {
            h ^= value;
            h = h.wrapping_mul(0x0100_0193);
        };
        mix(self.ticks);
        mix(self.world as u32);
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
            mix(enemy.squash as u32);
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
            mix(cloud.x.to_bits());
            mix(cloud.timer as u32);
        }
        h
    }
}

fn make_enemies() -> Vec<Enemy> {
    vec![
        Enemy::new(600.0, 450.0, 750.0, -0.75),
        Enemy::new(1800.0, 1600.0, 2000.0, 0.75),
    ]
}

fn make_mushrooms() -> Vec<Mushroom> {
    vec![
        Mushroom::new(420.0),
        Mushroom::new(880.0),
        Mushroom::new(1780.0),
    ]
}

fn solid_rects() -> [Rect; 6] {
    [
        Rect::new(
            GROUND_SEGMENTS[0].0,
            GROUND_Y,
            GROUND_SEGMENTS[0].1 - GROUND_SEGMENTS[0].0,
            110.0,
        ),
        Rect::new(
            GROUND_SEGMENTS[1].0,
            GROUND_Y,
            GROUND_SEGMENTS[1].1 - GROUND_SEGMENTS[1].0,
            110.0,
        ),
        Rect::new(PLATFORMS[0].0, PLATFORMS[0].1, PLATFORMS[0].2, PLATFORMS[0].3),
        Rect::new(PLATFORMS[1].0, PLATFORMS[1].1, PLATFORMS[1].2, PLATFORMS[1].3),
        Rect::new(PLATFORMS[2].0, PLATFORMS[2].1, PLATFORMS[2].2, PLATFORMS[2].3),
        Rect::new(PLATFORMS[3].0, PLATFORMS[3].1, PLATFORMS[3].2, PLATFORMS[3].3),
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
        GAME = Some(Game::new(seed));
    }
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

    draw_sky();
    draw_clouds(camera);
    draw_hills(camera);
    draw_background_trees(camera);
    draw_pits(camera);
    draw_ground(camera);
    draw_platforms(camera);
    draw_goal(camera);
    draw_mushrooms(g, camera);
    draw_enemies(g, camera);
    draw_rain(g, camera);
    draw_fireballs(g, camera);
    draw_player(g, camera);
    draw_foreground(camera);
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
    let clouds = [(100.0, 70.0), (620.0, 120.0), (1150.0, 50.0)];
    for (x, y) in clouds {
        blit(S_CLOUD, (x - camera * 0.2) as i32, y as i32, false, 255);
    }
}

fn draw_hills(camera: f32) {
    let hills = [(0.0, 290.0), (560.0, 310.0), (1150.0, 280.0)];
    for (x, y) in hills {
        blit(S_HILL, (x - camera * 0.35) as i32, y as i32, false, 255);
    }
}

fn draw_background_trees(camera: f32) {
    let trees = [(150.0, 430.0), (780.0, 430.0), (1450.0, 430.0)];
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

fn draw_goal(camera: f32) {
    blit(S_GOAL, (GOAL_X - camera) as i32, GOAL_Y as i32, false, 255);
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
            1 => blit(
                S_BABY,
                (mushroom.x - camera) as i32,
                (mushroom.y - 48.0) as i32,
                false,
                255,
            ),
            _ => {}
        }
    }
}

fn draw_enemies(g: &Game, camera: f32) {
    for enemy in g.enemies.iter() {
        if !enemy.alive {
            continue;
        }
        let frame = (enemy.anim / 8) % 3;
        let slot = match frame {
            0 => S_ENEMY0,
            1 => S_ENEMY1,
            _ => S_ENEMY2,
        };
        let x = (enemy.x + ENEMY_W * 0.5 - 36.0 - camera) as i32;
        let y = (enemy.y + ENEMY_H * 0.5 - 36.0) as i32;
        let alpha = if enemy.stun > 0 { 150 } else { 255 };
        blit(slot, x, y, enemy.vx < 0.0, alpha);
    }
}

fn draw_rain(g: &Game, camera: f32) {
    for cloud in g.rain.iter() {
        let x = (cloud.x - camera) as i32;
        let y = cloud.y as i32;
        fill_rect(x - 70, y + 20, 140, 26, CLOUD_DARK);
        fill_rect(x - 86, y + 30, 172, 18, CLOUD_DARK);
        fill_rect(x - 58, y + 12, 116, 18, CLOUD_LIGHT);
        for i in 0..12 {
            let drop_x = x - 80 + ((i * 37 + (g.ticks as i32 / 3)) % 160);
            let drop_y = y + 44 + ((i * 19 + (g.ticks as i32 / 2)) % 80);
            fill_rect(drop_x, drop_y, 2, 10, RAIN_DROP);
        }
    }
}

fn draw_fireballs(g: &Game, camera: f32) {
    for fireball in g.fireballs.iter() {
        let x = (fireball.x - camera) as i32;
        let y = fireball.y as i32;
        fill_rect(x - 10, y - 10, 20, 20, FIRE_CORE);
        fill_rect(x - 5, y - 5, 10, 10, FIRE_HOT);
    }
}

fn draw_player(g: &Game, camera: f32) {
    let p = &g.player;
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
    let bushes = [(250.0, 492.0), (980.0, 492.0), (1720.0, 492.0)];
    for (x, y) in bushes {
        blit(S_BUSH, (x - camera) as i32, y as i32, false, 255);
    }
    let tufts = [
        (110.0, 562.0),
        (560.0, 562.0),
        (1240.0, 562.0),
        (1880.0, 562.0),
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

fn blit(slot: usize, x: i32, y: i32, flip: bool, alpha: u32) {
    blit_clip(slot, x, y, flip, alpha, 0, 0, W as i32, H as i32);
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
