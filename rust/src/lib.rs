#![allow(static_mut_refs)]

//! Deterministic Earth-1 platformer kernel for the Lumentera wasm spike.
//!
//! The guest owns the simulation and an RGBA8888 framebuffer. It knows nothing
//! about the DOM, network, wall clock, or audio devices. The JS hypervisor feeds
//! decoded sprites into sprite slots and plays the sound cues returned by
//! `app_tick`.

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

const INPUT_LEFT: u32 = 1 << 0;
const INPUT_RIGHT: u32 = 1 << 1;
const INPUT_JUMP_PRESSED: u32 = 1 << 3;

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

struct Game {
    player: Player,
    enemies: Vec<Enemy>,
    mushrooms: Vec<Mushroom>,
    score: u32,
    lives: i32,
    ticks: u32,
    complete: bool,
    camera: f32,
    sounds: u32,
    seed: u32,
}

impl Game {
    fn new(seed: u32) -> Self {
        Self {
            player: Player::new(),
            enemies: make_enemies(),
            mushrooms: make_mushrooms(),
            score: 0,
            lives: 5,
            ticks: 0,
            complete: false,
            camera: 0.0,
            sounds: 0,
            seed,
        }
    }

    fn tick(&mut self, input: u32) -> u32 {
        self.ticks = self.ticks.wrapping_add(1);
        self.sounds = 0;
        if self.complete {
            return 0;
        }

        let left = input & INPUT_LEFT != 0;
        let right = input & INPUT_RIGHT != 0;
        let jump_pressed = input & INPUT_JUMP_PRESSED != 0;
        let prev_bottom = self.player.y + PLAYER_H;

        if self.player.invincible > 0 {
            self.player.invincible -= 1;
        }

        let target = if left && !right {
            -WALK_SPEED
        } else if right && !left {
            WALK_SPEED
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
            self.player.vy = JUMP_SPEED;
            self.player.on_ground = false;
            self.sounds |= SND_JUMP;
        }

        self.player.vy = (self.player.vy + GRAVITY).min(MAX_FALL);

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

        self.player.on_ground = false;
        self.player.y += self.player.vy;
        for solid in solids.iter() {
            if self.player.rect().intersects(solid) {
                if self.player.vy > 0.0 {
                    self.player.y = solid.y - PLAYER_H;
                    self.player.vy = 0.0;
                    self.player.on_ground = true;
                } else if self.player.vy < 0.0 {
                    self.player.y = solid.y + solid.h;
                    self.player.vy = 0.0;
                }
            }
        }

        for enemy in self.enemies.iter_mut() {
            if !enemy.alive {
                if enemy.squash > 0 {
                    enemy.squash -= 1;
                }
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
                } else if self.player.invincible <= 0 {
                    self.player.invincible = 120;
                    self.player.vx = -(self.player.facing as f32) * 4.0;
                    self.player.vy = -5.0;
                    self.lives -= 1;
                    self.sounds |= SND_HURT;
                    if self.lives <= 0 {
                        self.full_reset();
                        return self.sounds;
                    }
                }
            }
        }

        for mushroom in self.mushrooms.iter_mut() {
            match mushroom.state {
                0 => {
                    let trigger = Rect::new(mushroom.x - 5.0, mushroom.y - 34.0 - 4.0, 58.0 + 10.0, 34.0 + 8.0);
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

        let target_camera = (self.player.x + PLAYER_W * 0.5 - W as f32 * 0.5)
            .clamp(0.0, LEVEL_W - W as f32);
        self.camera += (target_camera - self.camera) * 0.15;

        self.sounds
    }

    fn respawn_player(&mut self) {
        self.player = Player::new();
        self.player.invincible = 90;
        self.camera = 0.0;
    }

    fn full_reset(&mut self) {
        let seed = self.seed;
        *self = Game::new(seed);
    }

    fn state_hash(&self) -> u32 {
        let mut h: u32 = 0x811c_9dc5;
        let mut mix = |value: u32| {
            h ^= value;
            h = h.wrapping_mul(0x0100_0193);
        };
        mix(self.ticks);
        mix(self.player.x.to_bits());
        mix(self.player.y.to_bits());
        mix(self.player.vx.to_bits());
        mix(self.player.vy.to_bits());
        mix(self.player.facing as u32);
        mix(self.player.invincible as u32);
        mix(self.player.on_ground as u32);
        mix(self.score);
        mix(self.lives as u32);
        mix(self.complete as u32);
        mix(self.camera.to_bits());
        for enemy in self.enemies.iter() {
            mix(enemy.x.to_bits());
            mix(enemy.y.to_bits());
            mix(enemy.alive as u32);
            mix(enemy.squash as u32);
        }
        for mushroom in self.mushrooms.iter() {
            mix(mushroom.x.to_bits());
            mix(mushroom.state as u32);
            mix(mushroom.timer as u32);
            mix(mushroom.released as u32);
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
        Rect::new(GROUND_SEGMENTS[0].0, GROUND_Y, GROUND_SEGMENTS[0].1 - GROUND_SEGMENTS[0].0, 110.0),
        Rect::new(GROUND_SEGMENTS[1].0, GROUND_Y, GROUND_SEGMENTS[1].1 - GROUND_SEGMENTS[1].0, 110.0),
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
    draw_sky();
    draw_clouds(g.camera);
    draw_hills(g.camera);
    draw_background_trees(g.camera);
    draw_pits(g.camera);
    draw_ground(g.camera);
    draw_platforms(g.camera);
    draw_goal(g.camera);
    draw_mushrooms(g);
    draw_enemies(g);
    draw_player(g);
    draw_foreground(g.camera);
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

fn draw_mushrooms(g: &Game) {
    for mushroom in g.mushrooms.iter() {
        match mushroom.state {
            0 => blit(
                S_DEAD,
                (mushroom.x - g.camera) as i32,
                (mushroom.y - 34.0) as i32,
                false,
                255,
            ),
            1 => blit(
                S_BABY,
                (mushroom.x - g.camera) as i32,
                (mushroom.y - 48.0) as i32,
                false,
                255,
            ),
            _ => {}
        }
    }
}

fn draw_enemies(g: &Game) {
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
        let x = (enemy.x + ENEMY_W * 0.5 - 36.0 - g.camera) as i32;
        let y = (enemy.y + ENEMY_H * 0.5 - 36.0) as i32;
        blit(slot, x, y, enemy.vx < 0.0, 255);
    }
}

fn draw_player(g: &Game) {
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
    let x = (p.x + PLAYER_W * 0.5 - 80.0 - g.camera) as i32;
    let y = (p.y + PLAYER_H - 160.0) as i32;
    blit(slot, x, y, p.facing < 0, alpha);
}

fn draw_foreground(camera: f32) {
    let bushes = [(250.0, 492.0), (980.0, 492.0), (1720.0, 492.0)];
    for (x, y) in bushes {
        blit(S_BUSH, (x - camera) as i32, y as i32, false, 255);
    }
    let tufts = [(110.0, 562.0), (560.0, 562.0), (1240.0, 562.0), (1880.0, 562.0)];
    for (x, y) in tufts {
        blit(S_TUFT, (x - camera) as i32, y as i32, false, 255);
    }
}

// ---------------------------------------------------------------------------
// Primitives
// ---------------------------------------------------------------------------

fn lerp_u8(a: u8, b: u8, t: f32) -> u8 {
    (a as f32 + (b as f32 - a as f32) * t).round().clamp(0.0, 255.0) as u8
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
