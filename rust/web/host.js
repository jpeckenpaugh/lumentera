// Lumentera Rust/WASM hypervisor.
//
// The guest is a deterministic kernel. This file owns everything the guest
// deliberately does not: asset fetch/decode/staging, world theme swaps, input,
// the fixed-step clock, WebAudio, canvas presentation, and the HUD overlay.

const W = 1280;
const H = 720;
const STEP_MS = 1000 / 60;
const COARSE = window.matchMedia('(pointer: coarse)').matches;

const WORLDS = [
  {
    name: 'EARTH',
    hero: {
      idle: '../../assets/sprites/tree_hero_frames/1_idle.png',
      run1: '../../assets/sprites/tree_hero_frames/2_run_1.png',
      run2: '../../assets/sprites/tree_hero_frames/3_run_2.png',
      jump: '../../assets/sprites/tree_hero_frames/4_jump.png',
    },
    grass: '../../assets/sprites/environment/grass_tile.png',
    hill: '../../assets/sprites/environment/hills/hill_01.png',
    cloud: '../../assets/sprites/environment/clouds/cloud_01.png',
    tree: '../../assets/sprites/nature/tree_bg_01.png',
    bush: '../../assets/sprites/nature/bush_01.png',
    tuft: '../../assets/sprites/nature/grass_tuft_01.png',
    goal: '../../assets/sprites/nature/tree_of_life.png',
    refinery: '../../assets/sprites/environment/oil_refinery_goal.png',
  },
  {
    name: 'WATER',
    hero: {
      idle: '../../assets/sprites/mushroom_hero_modern_frames/1_idle.png',
      run1: '../../assets/sprites/mushroom_hero_modern_frames/2_run_1.png',
      run2: '../../assets/sprites/mushroom_hero_modern_frames/3_run_2.png',
      jump: '../../assets/sprites/mushroom_hero_modern_frames/4_jump.png',
    },
    grass: '../../assets/sprites/environment/water/grass_strip.png',
    hill: '../../assets/sprites/environment/water/hills/hill_01.png',
    cloud: '../../assets/sprites/environment/water/clouds/cloud_01.png',
    tree: '../../assets/sprites/nature/water/tree_bg_01.png',
    bush: '../../assets/sprites/nature/water/bush_01.png',
    tuft: '../../assets/sprites/nature/water/grass_tuft_01.png',
    goal: '../../assets/sprites/nature/water/tree_of_life.png',
    refinery: '../../assets/sprites/environment/water/oil_refinery_goal.png',
  },
  {
    name: 'AIR',
    hero: {
      idle: '../../assets/sprites/winged_turtle_modern_frames/1_idle.png',
      run1: '../../assets/sprites/winged_turtle_modern_frames/2_run_1.png',
      run2: '../../assets/sprites/winged_turtle_modern_frames/3_run_2.png',
      jump: '../../assets/sprites/winged_turtle_modern_frames/4_jump_flap.png',
    },
    grass: '../../assets/sprites/environment/air/grass_strip.png',
    hill: '../../assets/sprites/environment/air/hills/hill_01.png',
    cloud: '../../assets/sprites/environment/air/clouds/cloud_01.png',
    tree: '../../assets/sprites/nature/air/tree_bg_01.png',
    bush: '../../assets/sprites/nature/air/bush_01.png',
    tuft: '../../assets/sprites/nature/air/grass_tuft_01.png',
    goal: '../../assets/sprites/nature/air/tree_of_life.png',
    refinery: '../../assets/sprites/environment/air/oil_refinery_goal.png',
  },
  {
    name: 'FIRE',
    hero: {
      idle: '../../assets/sprites/wolf_hero_frames/1_idle.png',
      run1: '../../assets/sprites/wolf_hero_frames/2_run_1.png',
      run2: '../../assets/sprites/wolf_hero_frames/3_run_2.png',
      jump: '../../assets/sprites/wolf_hero_frames/4_jump.png',
    },
    grass: '../../assets/sprites/environment/fire/grass_strip.png',
    hill: '../../assets/sprites/environment/fire/hills/hill_01.png',
    cloud: '../../assets/sprites/environment/fire/clouds/cloud_01.png',
    tree: '../../assets/sprites/nature/fire/tree_bg_01.png',
    bush: '../../assets/sprites/nature/fire/bush_01.png',
    tuft: '../../assets/sprites/nature/fire/grass_tuft_01.png',
    goal: '../../assets/sprites/nature/fire/tree_of_life.png',
    refinery: '../../assets/sprites/environment/fire/oil_refinery_goal.png',
  },
];

const ENEMY = [
  '../../assets/sprites/extractor_worker/1_walk.png',
  '../../assets/sprites/extractor_worker/2_walk.png',
  '../../assets/sprites/extractor_worker/3_walk.png',
];
const DEAD = '../../assets/sprites/restoration/dead_mushroom.png';
const BABY = '../../assets/sprites/restoration/baby_mushroom.png';

function worldSprites(world) {
  const theme = WORLDS[world];
  return [
    { slot: 0, url: theme.hero.idle, w: 160, h: 160, fit: 'contain-bottom' },
    { slot: 1, url: theme.hero.run1, w: 160, h: 160, fit: 'contain-bottom' },
    { slot: 2, url: theme.hero.run2, w: 160, h: 160, fit: 'contain-bottom' },
    { slot: 3, url: theme.hero.jump, w: 160, h: 160, fit: 'contain-bottom' },
    { slot: 4, url: ENEMY[0], w: 72, h: 72, fit: 'stretch' },
    { slot: 5, url: ENEMY[1], w: 72, h: 72, fit: 'stretch' },
    { slot: 6, url: ENEMY[2], w: 72, h: 72, fit: 'stretch' },
    { slot: 7, url: DEAD, w: 58, h: 34, fit: 'stretch' },
    { slot: 8, url: BABY, w: 54, h: 48, fit: 'stretch' },
    { slot: 10, url: theme.goal, w: 270, h: 360, fit: 'cover' },
    { slot: 11, url: theme.grass, w: 550, h: 101, fit: 'cover-top' },
    { slot: 12, url: theme.hill, w: 512, h: 320, fit: 'cover' },
    { slot: 13, url: theme.cloud, w: 384, h: 192, fit: 'cover' },
    { slot: 14, url: theme.tree, w: 84, h: 180, fit: 'cover' },
    { slot: 15, url: theme.bush, w: 145, h: 118, fit: 'cover' },
    { slot: 16, url: theme.tuft, w: 102, h: 48, fit: 'cover' },
    { slot: 18, url: theme.refinery, w: 270, h: 360, fit: 'cover' },
  ];
}

const canvas = document.getElementById('screen');
const ctx = canvas.getContext('2d', { alpha: false });
const loadingEl = document.getElementById('loading');
const errorEl = document.getElementById('error');
const hintEl = document.getElementById('hint');
const titleEl = document.getElementById('title');
const pauseEl = document.getElementById('pause');

let guest = null;
let image = null;
let running = false;
let started = false;
let worldLoading = true;
let paused = false;
let currentWorld = 0;
let currentStage = 1;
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
let recording = false;
let recordedInputs = null;
let recordedEndHash = 0;
let replayInputs = null;
let replayIndex = 0;
let replayMessage = '';
let replayMessageUntil = 0;
let lastReplayResult = null;

const held = { left: false, right: false, jump: false, down: false, up: false };
const pressed = { jump: false, down: false, up: false, fire: false };
const padHeld = { left: false, right: false, jump: false };
const padPrev = { jump: false, pound: false, rain: false, fire: false };

function pollGamepad() {
  const pads = navigator.getGamepads ? navigator.getGamepads() : [];
  let pad = null;
  for (const candidate of pads) {
    if (candidate && candidate.connected) {
      pad = candidate;
      break;
    }
  }
  if (!pad) {
    padHeld.left = padHeld.right = padHeld.jump = false;
    padPrev.jump = padPrev.pound = padPrev.rain = padPrev.fire = false;
    return;
  }
  const axis = pad.axes[0] ?? 0;
  const button = (index) => Boolean(pad.buttons[index] && pad.buttons[index].pressed);
  const jump = button(0);
  const pound = button(1) || button(13);
  const rain = button(3) || button(12);
  const fire = button(2);
  padHeld.left = axis < -0.35 || button(14);
  padHeld.right = axis > 0.35 || button(15);
  padHeld.jump = jump;
  if (jump && !padPrev.jump) pressed.jump = true;
  if (pound && !padPrev.pound) pressed.down = true;
  if (rain && !padPrev.rain) pressed.up = true;
  if (fire && !padPrev.fire) pressed.fire = true;
  padPrev.jump = jump;
  padPrev.pound = pound;
  padPrev.rain = rain;
  padPrev.fire = fire;
}

// ---------------------------------------------------------------------------
// Audio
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
  if (mask & 32) { sequence([[880, 0.05], [660, 0.05], [440, 0.08]], 'sawtooth'); soundEvents += 1; }
  if (mask & 64) { sequence([[1200, 0.05], [1500, 0.06], [1800, 0.08]], 'sine'); soundEvents += 1; }
  if (mask & 128) { sequence([[110, 0.08], [70, 0.12]], 'triangle', 0.3); soundEvents += 1; }
  if (mask & 256) { sequence([[300, 0.06], [520, 0.08], [760, 0.1]], 'triangle'); soundEvents += 1; }
}

// ---------------------------------------------------------------------------
// Asset staging
// ---------------------------------------------------------------------------

const spriteCache = new Map();

async function loadSprite(exports, spec) {
  const key = `${spec.url}|${spec.w}x${spec.h}|${spec.fit}`;
  let pixels = spriteCache.get(key);
  if (!pixels) {
    const response = await fetch(spec.url, { cache: 'no-store' });
    if (!response.ok) throw new Error(`${spec.url} -> HTTP ${response.status}`);
    const bitmap = await createImageBitmap(await response.blob());

    const work = document.createElement('canvas');
    work.width = spec.w;
    work.height = spec.h;
    const wctx = work.getContext('2d', { willReadFrequently: true });
    wctx.imageSmoothingEnabled = true;
    wctx.imageSmoothingQuality = 'high';
    wctx.clearRect(0, 0, spec.w, spec.h);

    const bw = bitmap.width;
    const bh = bitmap.height;
    if (spec.fit === 'contain-bottom') {
      const scale = Math.min(spec.w / bw, spec.h / bh);
      const dw = Math.max(1, Math.round(bw * scale));
      const dh = Math.max(1, Math.round(bh * scale));
      wctx.drawImage(bitmap, Math.round((spec.w - dw) / 2), spec.h - dh, dw, dh);
    } else if (spec.fit === 'cover' || spec.fit === 'cover-top') {
      const scale = Math.max(spec.w / bw, spec.h / bh);
      const dw = Math.max(1, Math.round(bw * scale));
      const dh = Math.max(1, Math.round(bh * scale));
      const dx = Math.round((spec.w - dw) / 2);
      const dy = spec.fit === 'cover-top' ? 0 : Math.round((spec.h - dh) / 2);
      wctx.drawImage(bitmap, dx, dy, dw, dh);
    } else {
      wctx.drawImage(bitmap, 0, 0, spec.w, spec.h);
    }
    bitmap.close?.();
    pixels = wctx.getImageData(0, 0, spec.w, spec.h).data;
    spriteCache.set(key, pixels);
  }

  const staging = exports.app_sprite_staging_ptr();
  const heap = new Uint8Array(exports.memory.buffer);
  heap.set(pixels, staging);
  if (!exports.app_sprite_commit(spec.slot, spec.w, spec.h)) {
    throw new Error(`guest rejected sprite slot ${spec.slot}`);
  }
}

async function loadFontAtlas(exports) {
  const cellW = 24;
  const cellH = 32;
  const cols = 12;
  const rows = 8;
  const atlas = document.createElement('canvas');
  atlas.width = cols * cellW;
  atlas.height = rows * cellH;
  const actx = atlas.getContext('2d', { willReadFrequently: true });
  actx.clearRect(0, 0, atlas.width, atlas.height);
  actx.fillStyle = '#ffffff';
  actx.textBaseline = 'top';
  actx.textAlign = 'left';
  actx.font = 'bold 20px ui-monospace, Menlo, monospace';
  for (let code = 32; code <= 127; code++) {
    const index = code - 32;
    const col = index % cols;
    const row = Math.floor(index / cols);
    actx.fillText(String.fromCharCode(code), col * cellW + 1, row * cellH + 2);
  }
  const pixels = actx.getImageData(0, 0, atlas.width, atlas.height).data;
  const staging = exports.app_sprite_staging_ptr();
  const heap = new Uint8Array(exports.memory.buffer);
  heap.set(pixels, staging);
  if (!exports.app_sprite_commit(17, atlas.width, atlas.height)) {
    throw new Error('guest rejected font atlas');
  }
}

async function setWorld(index) {
  if (!guest || worldLoading || index === currentWorld) return;
  worldLoading = true;
  loadingEl.hidden = false;
  loadingEl.textContent = `Loading ${WORLDS[index].name}…`;
  try {
    for (const spec of worldSprites(index)) {
      await loadSprite(guest.exports, spec);
    }
    guest.exports.app_set_world(index);
    currentWorld = index;
    setHudMessage(`${WORLDS[index].name} READY`, 900);
  } catch (error) {
    console.error(error);
    setHudMessage('WORLD LOAD FAILED', 2000);
  } finally {
    loadingEl.hidden = true;
    worldLoading = false;
    last = performance.now();
    accumulator = 0;
  }
}

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------

function setHudMessage(text, ms = 900) {
  hudMessage = text;
  hudMessageUntil = performance.now() + ms;
}

function setReplayMessage(text, ms = 1500) {
  replayMessage = text;
  replayMessageUntil = performance.now() + ms;
}

function resetRun() {
  for (const key of Object.keys(pressed)) pressed[key] = false;
  recording = false;
  replayInputs = null;
  guest.exports.app_reset(0xC0FFEE);
  guest.exports.app_set_world(currentWorld);
  guest.exports.app_set_stage(currentStage);
  setHudMessage('RUN RESET');
}

function startRecording() {
  recording = true;
  recordedInputs = [];
  recordedEndHash = 0;
  replayInputs = null;
  for (const key of Object.keys(pressed)) pressed[key] = false;
  guest.exports.app_reset(0xC0FFEE);
  guest.exports.app_set_world(currentWorld);
  guest.exports.app_set_stage(currentStage);
  setReplayMessage('RECORDING', 1200);
}

function stopRecording() {
  if (!recording) return;
  recording = false;
  recordedEndHash = guest.exports.app_state_hash() >>> 0;
  setReplayMessage(`RECORDED ${recordedInputs.length} TICKS`, 1600);
}

function startReplay() {
  if (recording) stopRecording();
  if (!recordedInputs || recordedInputs.length === 0) {
    setReplayMessage('NOTHING RECORDED', 1200);
    return;
  }
  replayInputs = recordedInputs;
  replayIndex = 0;
  for (const key of Object.keys(pressed)) pressed[key] = false;
  guest.exports.app_reset(0xC0FFEE);
  guest.exports.app_set_world(currentWorld);
  guest.exports.app_set_stage(currentStage);
  setReplayMessage(`REPLAY ${recordedInputs.length} TICKS`, 1200);
}

async function nextWorld() {
  if (!guest || worldLoading) return;
  let nextWorld = currentWorld;
  let nextStage = currentStage;
  if (currentWorld < WORLDS.length - 1) {
    nextWorld = currentWorld + 1;
  } else if (currentStage < 3) {
    nextWorld = 0;
    nextStage = currentStage + 1;
  } else {
    nextWorld = 0;
    nextStage = 1;
    setHudMessage('CAMPAIGN COMPLETE — TIER 1', 3000);
  }
  currentStage = nextStage;
  recording = false;
  replayInputs = null;
  guest.exports.app_reset(0xC0FFEE);
  await setWorld(nextWorld);
  guest.exports.app_set_stage(nextStage);
  last = performance.now();
  accumulator = 0;
  setHudMessage(`${WORLDS[nextWorld].name} ${nextStage} READY`, 900);
}

async function startGame(index) {
  if (!guest || worldLoading || started) return;
  ensureAudio();
  if (index !== currentWorld) {
    await setWorld(index);
  }
  started = true;
  paused = false;
  pauseEl.hidden = true;
  titleEl.hidden = true;
  hintEl.hidden = false;
  currentStage = 1;
  guest.exports.app_set_stage(currentStage);
  last = performance.now();
  accumulator = 0;
  canvas.focus();
}

for (const button of titleEl.querySelectorAll('button[data-world]')) {
  button.addEventListener('click', (event) => {
    event.stopPropagation();
    startGame(Number(button.dataset.world));
  });
}
titleEl.addEventListener('click', () => startGame(currentWorld));

window.addEventListener('keydown', (event) => {
  ensureAudio();
  const key = event.key.toLowerCase();
  if (!started) {
    if (key === 'enter') {
      event.preventDefault();
      startGame(currentWorld);
    } else if (['1', '2', '3', '4'].includes(key)) {
      event.preventDefault();
      startGame(Number(key) - 1);
    }
    return;
  }
  if (['arrowleft', 'arrowright', 'arrowup', 'arrowdown', ' '].includes(key)) {
    event.preventDefault();
  }
  if (key === 'escape' && !event.repeat) {
    event.preventDefault();
    paused = !paused;
    pauseEl.hidden = !paused;
    if (!paused) {
      last = performance.now();
      accumulator = 0;
    }
    return;
  }
  if (key === 'a' || key === 'arrowleft') held.left = true;
  if (key === 'd' || key === 'arrowright') held.right = true;
  if (key === 'w' || key === ' ') {
    if (!held.jump) pressed.jump = true;
    held.jump = true;
  }
  if (key === 'arrowup') {
    if (!held.up) pressed.up = true;
    held.up = true;
  }
  if (key === 's' || key === 'arrowdown') {
    if (!held.down) pressed.down = true;
    held.down = true;
  }
  if (key === 'control') pressed.fire = true;
  if (key === 'r' && !event.repeat) resetRun();
  if (key === 'g' && !event.repeat) {
    if (recording) stopRecording();
    else startRecording();
  }
  if (key === 'p' && !event.repeat) startReplay();
  if (key === 'enter' && !event.repeat && guest.exports.app_complete()) {
    event.preventDefault();
    nextWorld();
  }
  if (key === 'm' && !event.repeat) {
    muted = !muted;
    if (muted && audioCtx) audioCtx.suspend().catch(() => {});
    else if (audioCtx) audioCtx.resume().catch(() => {});
    setHudMessage(muted ? 'SOUND OFF' : 'SOUND ON');
  }
  if (['1', '2', '3', '4'].includes(key) && !event.repeat) {
    setWorld(Number(key) - 1);
  }
});

window.addEventListener('keyup', (event) => {
  const key = event.key.toLowerCase();
  if (key === 'a' || key === 'arrowleft') held.left = false;
  if (key === 'd' || key === 'arrowright') held.right = false;
  if (key === 'w' || key === ' ') held.jump = false;
  if (key === 'arrowup') held.up = false;
  if (key === 's' || key === 'arrowdown') held.down = false;
});

window.addEventListener('blur', () => {
  held.left = held.right = held.jump = held.down = held.up = false;
});

function touchAction(action, down) {
  if (!started) return;
  ensureAudio();
  if (action === 'left') held.left = down;
  if (action === 'right') held.right = down;
  if (action === 'jump') {
    if (down && !held.jump) pressed.jump = true;
    held.jump = down;
  }
  if (down && action === 'pound') pressed.down = true;
  if (down && action === 'rain') pressed.up = true;
  if (down && action === 'fire') pressed.fire = true;
}

for (const button of document.querySelectorAll('#touch button')) {
  const action = button.dataset.action;
  button.addEventListener('pointerdown', (event) => {
    event.preventDefault();
    try {
      button.setPointerCapture(event.pointerId);
    } catch (error) {
      // Synthetic events may not have an active pointer capture target.
    }
    touchAction(action, true);
  });
  const release = (event) => {
    event.preventDefault();
    touchAction(action, false);
  };
  button.addEventListener('pointerup', release);
  button.addEventListener('pointercancel', release);
  button.addEventListener('lostpointercapture', release);
}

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
  const area = exports.app_area();

  ctx.save();
  ctx.textBaseline = 'top';
  if (!COARSE) {
    ctx.fillStyle = 'rgba(5, 12, 9, 0.74)';
    ctx.fillRect(14, H - 78, 430, 60);
    ctx.fillStyle = '#b8d8c6';
    ctx.font = '14px ui-monospace, Menlo, monospace';
    ctx.fillText(`fps ${fps.toFixed(0).padStart(3, ' ')}   tick ${exports.app_ticks()}`, 28, H - 68);
    ctx.fillText(`state ${hex(exports.app_state_hash())}   fb ${hex(frameHash)}`, 28, H - 48);
    ctx.fillText(`sprites ${exports.app_sprite_count()}   world ${currentWorld}   stage ${currentStage}   area ${area}`, 28, H - 28);
  }

  if (hudMessage && performance.now() < hudMessageUntil) {
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(8, 20, 14, 0.82)';
    ctx.fillRect(W / 2 - 170, 88, 340, 40);
    ctx.fillStyle = '#ffd45a';
    ctx.font = 'bold 20px ui-sans-serif, system-ui, sans-serif';
    ctx.fillText(hudMessage, W / 2, 98);
    ctx.textAlign = 'left';
  }

  let status = null;
  if (replayInputs) status = `REPLAY ${replayIndex}/${replayInputs.length}`;
  else if (recording) status = `REC ${recordedInputs.length}`;
  else if (performance.now() < replayMessageUntil) status = replayMessage;
  if (status) {
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(8, 20, 14, 0.82)';
    ctx.fillRect(W / 2 - 145, 134, 290, 34);
    ctx.fillStyle = status.includes('MISMATCH') ? '#ff9b86' : '#ffd45a';
    ctx.font = 'bold 16px ui-monospace, Menlo, monospace';
    ctx.fillText(status, W / 2, 144);
    ctx.textAlign = 'left';
  }
  ctx.restore();
}

function hex(value) {
  return (value >>> 0).toString(16).padStart(8, '0');
}

function frame(now) {
  requestAnimationFrame(frame);
  if (!started || !running || worldLoading) {
    last = now;
    return;
  }
  if (paused) {
    last = now;
    return;
  }
  pollGamepad();
  accumulator += Math.min(now - last, 200);
  last = now;

  while (accumulator >= STEP_MS) {
    if (replayInputs && replayIndex >= replayInputs.length) {
      const actual = guest.exports.app_state_hash() >>> 0;
      lastReplayResult = {
        expected: recordedEndHash,
        actual,
        match: actual === recordedEndHash,
        ticks: guest.exports.app_ticks(),
      };
      replayInputs = null;
      setReplayMessage(
        actual === recordedEndHash ? 'REPLAY MATCH' : 'REPLAY MISMATCH',
        2600,
      );
      accumulator = 0;
      break;
    }
    let mask;
    if (replayInputs) {
      mask = replayInputs[replayIndex];
      replayIndex += 1;
    } else {
      mask =
        (held.left || padHeld.left ? 1 : 0) |
        (held.right || padHeld.right ? 2 : 0) |
        (held.jump || padHeld.jump ? 4 : 0) |
        (pressed.jump ? 8 : 0) |
        (pressed.down ? 16 : 0) |
        (pressed.up ? 32 : 0) |
        (pressed.fire ? 64 : 0);
      if (recording) recordedInputs.push(mask);
    }
    for (const key of Object.keys(pressed)) pressed[key] = false;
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

    await loadFontAtlas(guest.exports);
    for (const spec of worldSprites(0)) {
      await loadSprite(guest.exports, spec);
    }
    guest.exports.app_set_world(0);
    currentWorld = 0;
    worldLoading = false;
    loadingEl.hidden = true;
    hintEl.hidden = true;
    titleEl.hidden = false;
    running = true;
    window.__spike = {
      guest,
      exports: guest.exports,
      canvas,
      ctx,
      bootMs: performance.now() - bootStarted,
      setWorld,
      startGame,
      lastReplay: () => lastReplayResult,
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
    errorEl.textContent = `Spike failed to boot:\n\n${error}\n\nServe the project root with tools/serve_rust.py.`;
  }
}

boot();
