// Lumentera Rust/WASM spike hypervisor.
//
// The guest is a deterministic Earth-1 kernel. This file owns everything the
// guest deliberately does not: asset fetch/decode/staging, input, the fixed-step
// clock, WebAudio, canvas presentation, and the HUD overlay.

const W = 1280;
const H = 720;
const STEP_MS = 1000 / 60;

const SPRITES = [
  { slot: 0, url: '../../assets/sprites/tree_hero_frames/1_idle.png', w: 160, h: 160, fit: 'contain-bottom' },
  { slot: 1, url: '../../assets/sprites/tree_hero_frames/2_run_1.png', w: 160, h: 160, fit: 'contain-bottom' },
  { slot: 2, url: '../../assets/sprites/tree_hero_frames/3_run_2.png', w: 160, h: 160, fit: 'contain-bottom' },
  { slot: 3, url: '../../assets/sprites/tree_hero_frames/4_jump.png', w: 160, h: 160, fit: 'contain-bottom' },
  { slot: 4, url: '../../assets/sprites/extractor_worker/1_walk.png', w: 72, h: 72, fit: 'stretch' },
  { slot: 5, url: '../../assets/sprites/extractor_worker/2_walk.png', w: 72, h: 72, fit: 'stretch' },
  { slot: 6, url: '../../assets/sprites/extractor_worker/3_walk.png', w: 72, h: 72, fit: 'stretch' },
  { slot: 7, url: '../../assets/sprites/restoration/dead_mushroom.png', w: 58, h: 34, fit: 'stretch' },
  { slot: 8, url: '../../assets/sprites/restoration/baby_mushroom.png', w: 54, h: 48, fit: 'stretch' },
  { slot: 10, url: '../../assets/sprites/nature/tree_of_life.png', w: 270, h: 360, fit: 'stretch' },
  { slot: 11, url: '../../assets/sprites/environment/grass_tile.png', w: 550, h: 101, fit: 'stretch' },
  { slot: 12, url: '../../assets/sprites/environment/hills/hill_01.png', w: 512, h: 320, fit: 'stretch' },
  { slot: 13, url: '../../assets/sprites/environment/clouds/cloud_01.png', w: 384, h: 192, fit: 'stretch' },
  { slot: 14, url: '../../assets/sprites/nature/tree_bg_01.png', w: 84, h: 180, fit: 'stretch' },
  { slot: 15, url: '../../assets/sprites/nature/bush_01.png', w: 145, h: 118, fit: 'stretch' },
  { slot: 16, url: '../../assets/sprites/nature/grass_tuft_01.png', w: 102, h: 48, fit: 'stretch' },
];

const canvas = document.getElementById('screen');
const ctx = canvas.getContext('2d', { alpha: false });
const loadingEl = document.getElementById('loading');
const errorEl = document.getElementById('error');
const hintEl = document.getElementById('hint');

let guest = null;
let image = null;
let running = false;
let last = 0;
let accumulator = 0;
let frameCount = 0;
let fps = 0;
let fpsClock = performance.now();
let frameHash = 0;
let hudMessage = '';
let hudMessageUntil = 0;
let soundEvents = 0;
let bootStarted = performance.now();

const held = { left: false, right: false, jump: false };
let jumpPressed = false;

// ---------------------------------------------------------------------------
// Audio: the hypervisor owns the device, the guest only emits cue bits.
// ---------------------------------------------------------------------------

let audioCtx = null;
let masterGain = null;
let muted = false;

function ensureAudio() {
  if (!audioCtx) {
    const Ctor = window.AudioContext || window.webkitAudioContext;
    if (!Ctor) return;
    audioCtx = new Ctor();
    masterGain = audioCtx.createGain();
    masterGain.gain.value = 0.7;
    masterGain.connect(audioCtx.destination);
  }
  if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
}

function note(freq, start, duration, type = 'square', volume = 0.18) {
  if (!audioCtx || muted) return;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, start);
  gain.gain.setValueAtTime(0.0001, start);
  gain.gain.linearRampToValueAtTime(volume, start + 0.006);
  gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);
  osc.connect(gain);
  gain.connect(masterGain);
  osc.start(start);
  osc.stop(start + duration + 0.02);
}

function sequence(notes, type = 'square') {
  if (!audioCtx || muted) return;
  const start = audioCtx.currentTime + 0.005;
  let t = start;
  for (const [freq, duration] of notes) {
    note(freq, t, duration, type);
    t += duration + 0.018;
  }
}

function playSounds(mask) {
  ensureAudio();
  if (mask & 1) { sequence([[520, 0.055], [760, 0.065]]); soundEvents += 1; }
  if (mask & 2) { sequence([[1040, 0.045], [1560, 0.08]]); soundEvents += 1; }
  if (mask & 4) { sequence([[260, 0.07], [180, 0.08], [120, 0.07]], 'sawtooth'); soundEvents += 1; }
  if (mask & 8) { sequence([[620, 0.08], [780, 0.08], [930, 0.1], [1240, 0.16]], 'triangle'); soundEvents += 1; }
  if (mask & 16) { sequence([[420, 0.08], [300, 0.09], [190, 0.14]], 'sawtooth'); soundEvents += 1; }
}

// ---------------------------------------------------------------------------
// Asset staging: host decodes and pre-scales, guest receives RGBA slots.
// ---------------------------------------------------------------------------

async function loadSprite(exports, spec) {
  const response = await fetch(spec.url, { cache: 'no-store' });
  if (!response.ok) throw new Error(`${spec.url} -> HTTP ${response.status}`);
  const blob = await response.blob();
  const bitmap = await createImageBitmap(blob);

  const work = document.createElement('canvas');
  work.width = spec.w;
  work.height = spec.h;
  const wctx = work.getContext('2d', { willReadFrequently: true });
  wctx.imageSmoothingEnabled = true;
  wctx.imageSmoothingQuality = 'high';
  wctx.clearRect(0, 0, spec.w, spec.h);

  if (spec.fit === 'contain-bottom') {
    const scale = Math.min(spec.w / bitmap.width, spec.h / bitmap.height);
    const dw = Math.max(1, Math.round(bitmap.width * scale));
    const dh = Math.max(1, Math.round(bitmap.height * scale));
    wctx.drawImage(bitmap, Math.round((spec.w - dw) / 2), spec.h - dh, dw, dh);
  } else {
    wctx.drawImage(bitmap, 0, 0, spec.w, spec.h);
  }
  bitmap.close?.();

  const pixels = wctx.getImageData(0, 0, spec.w, spec.h).data;
  const staging = exports.app_sprite_staging_ptr();
  const heap = new Uint8Array(exports.memory.buffer);
  heap.set(pixels, staging);
  if (!exports.app_sprite_commit(spec.slot, spec.w, spec.h)) {
    throw new Error(`guest rejected sprite slot ${spec.slot}`);
  }
}

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------

function setHudMessage(text, ms = 900) {
  hudMessage = text;
  hudMessageUntil = performance.now() + ms;
}

function resetRun() {
  jumpPressed = false;
  guest.exports.app_reset(0xC0FFEE);
  setHudMessage('RUN RESET');
}

window.addEventListener('keydown', (event) => {
  ensureAudio();
  const key = event.key.toLowerCase();
  if (['arrowleft', 'arrowright', 'arrowup', 'arrowdown', ' '].includes(key)) {
    event.preventDefault();
  }
  if (key === 'a' || key === 'arrowleft') held.left = true;
  if (key === 'd' || key === 'arrowright') held.right = true;
  if (key === 'w' || key === 'arrowup' || key === ' ') {
    if (!held.jump) jumpPressed = true;
    held.jump = true;
  }
  if (key === 'r' && !event.repeat) resetRun();
  if (key === 'm' && !event.repeat) {
    muted = !muted;
    if (muted && audioCtx) audioCtx.suspend().catch(() => {});
    else if (audioCtx) audioCtx.resume().catch(() => {});
    setHudMessage(muted ? 'SOUND OFF' : 'SOUND ON');
  }
});

window.addEventListener('keyup', (event) => {
  const key = event.key.toLowerCase();
  if (key === 'a' || key === 'arrowleft') held.left = false;
  if (key === 'd' || key === 'arrowright') held.right = false;
  if (key === 'w' || key === 'arrowup' || key === ' ') held.jump = false;
});

window.addEventListener('blur', () => {
  held.left = held.right = held.jump = false;
});

window.addEventListener('pointerdown', () => {
  ensureAudio();
  canvas.focus();
});

// ---------------------------------------------------------------------------
// Presentation
// ---------------------------------------------------------------------------

function blit() {
  const ptr = guest.exports.app_framebuffer();
  const bytes = new Uint8Array(guest.exports.memory.buffer, ptr, W * H * 4);
  image.data.set(bytes);
  ctx.putImageData(image, 0, 0);
}

function drawHud() {
  const exports = guest.exports;
  const score = exports.app_score();
  const lives = exports.app_lives();
  const complete = exports.app_complete() !== 0;

  ctx.save();
  ctx.textBaseline = 'top';
  ctx.fillStyle = 'rgba(8, 20, 14, 0.72)';
  ctx.fillRect(14, 12, 468, 42);
  ctx.fillStyle = '#eaf6ef';
  ctx.font = 'bold 22px ui-sans-serif, system-ui, sans-serif';
  ctx.fillText(`SPORES ${score}    LIVES ${lives}    EARTH 1`, 28, 22);

  ctx.fillStyle = 'rgba(255, 212, 90, 0.92)';
  ctx.font = 'bold 14px ui-monospace, Menlo, monospace';
  ctx.textAlign = 'right';
  ctx.fillText('RUST · WASM · HOST-FED SPRITES', W - 24, 22);
  ctx.textAlign = 'left';

  ctx.fillStyle = 'rgba(5, 12, 9, 0.74)';
  ctx.fillRect(14, H - 78, 430, 60);
  ctx.fillStyle = '#b8d8c6';
  ctx.font = '14px ui-monospace, Menlo, monospace';
  ctx.fillText(`fps ${fps.toFixed(0).padStart(3, ' ')}   tick ${exports.app_ticks()}`, 28, H - 68);
  ctx.fillText(`state ${hex(exports.app_state_hash())}   fb ${hex(frameHash)}`, 28, H - 48);
  ctx.fillText(`sprites ${exports.app_sprite_count()}   step 60 Hz`, 28, H - 28);

  if (hudMessage && performance.now() < hudMessageUntil) {
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(8, 20, 14, 0.82)';
    ctx.fillRect(W / 2 - 150, 78, 300, 40);
    ctx.fillStyle = '#ffd45a';
    ctx.font = 'bold 20px ui-sans-serif, system-ui, sans-serif';
    ctx.fillText(hudMessage, W / 2, 88);
    ctx.textAlign = 'left';
  }

  if (complete) {
    ctx.fillStyle = 'rgba(6, 12, 9, 0.62)';
    ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffd45a';
    ctx.font = 'bold 54px ui-sans-serif, system-ui, sans-serif';
    ctx.fillText('BALANCE RESTORED', W / 2, H / 2 - 70);
    ctx.fillStyle = '#eaf6ef';
    ctx.font = '22px ui-sans-serif, system-ui, sans-serif';
    ctx.fillText('Earth Level 1 · press R to run it again', W / 2, H / 2 + 4);
    ctx.textAlign = 'left';
  }
  ctx.restore();
}

function hex(value) {
  return (value >>> 0).toString(16).padStart(8, '0');
}

function frame(now) {
  if (!running) return;
  accumulator += Math.min(now - last, 200);
  last = now;

  while (accumulator >= STEP_MS) {
    const mask =
      (held.left ? 1 : 0) |
      (held.right ? 2 : 0) |
      (held.jump ? 4 : 0) |
      (jumpPressed ? 8 : 0);
    jumpPressed = false;
    const sounds = guest.exports.app_tick(mask) >>> 0;
    if (sounds) playSounds(sounds);
    accumulator -= STEP_MS;
  }

  guest.exports.app_render();
  blit();
  frameCount += 1;
  if (now - fpsClock >= 500) {
    fps = (frameCount * 1000) / (now - fpsClock);
    frameCount = 0;
    fpsClock = now;
  }
  if (guest.exports.app_ticks() % 30 < 2) {
    frameHash = guest.exports.app_fb_hash() >>> 0;
  }
  drawHud();
  requestAnimationFrame(frame);
}

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------

async function boot() {
  try {
    const response = await fetch('./guest.wasm', { cache: 'no-store' });
    if (!response.ok) throw new Error(`guest.wasm -> HTTP ${response.status}`);
    const bytes = await response.arrayBuffer();
    const { instance } = await WebAssembly.instantiate(bytes, {});
    guest = instance;

    if (!guest.exports.app_init(0xC0FFEE)) throw new Error('app_init failed');
    image = ctx.createImageData(W, H);

    for (const spec of SPRITES) {
      await loadSprite(guest.exports, spec);
    }

    loadingEl.hidden = true;
    hintEl.hidden = false;
    running = true;
    window.__spike = {
      guest,
      exports: guest.exports,
      canvas,
      ctx,
      bootMs: performance.now() - bootStarted,
      audio: () => ({ state: audioCtx ? audioCtx.state : 'none', muted, events: soundEvents }),
    };
    console.log('spike booted', Object.keys(guest.exports));
    last = performance.now();
    accumulator = 0;
    requestAnimationFrame(frame);
    canvas.focus();
  } catch (error) {
    console.error(error);
    loadingEl.hidden = true;
    errorEl.hidden = false;
    errorEl.textContent = `Spike failed to boot:\n\n${error}\n\nIf you opened index.html directly, serve the project root instead.`;
  }
}

boot();
