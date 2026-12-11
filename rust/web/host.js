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
  { name: 'EARTH' },
  { name: 'WATER' },
  { name: 'AIR' },
  { name: 'FIRE' },
];

const canvas = document.getElementById('screen');
const ctx = canvas.getContext('2d', { alpha: false });
const loadingEl = document.getElementById('loading');
const errorEl = document.getElementById('error');
const hintEl = document.getElementById('hint');
const titleEl = document.getElementById('title');
const pauseEl = document.getElementById('pause');
const campaignEl = document.getElementById('campaign');

let guest = null;
let image = null;
let atlasIndex = null;
let running = false;
let started = false;
let worldLoading = true;
let paused = false;
let campaignComplete = false;
let currentWorld = 0;
let currentStage = 1;
let last = 0;
let accumulator = 0;
let frameCount = 0;
let fps = 0;
let fpsClock = performance.now();
let renderMs = 0;
let blitMs = 0;
let tickMs = 0;
let showDebug = true;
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
let demoEnabled = false;
let demoTick = 0;
let demoStopReason = '';
let eventState = null;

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

const atlasCache = new Map();

async function loadAtlasWorld(index) {
  const info = atlasIndex.worlds[index];
  let decoded = atlasCache.get(info.image);
  if (!decoded) {
    const response = await fetch(`./atlas/${info.image}`, { cache: 'no-store' });
    if (!response.ok) throw new Error(`atlas/${info.image} -> HTTP ${response.status}`);
    const bitmap = await createImageBitmap(await response.blob());
    const work = document.createElement('canvas');
    work.width = info.width;
    work.height = info.height;
    const wctx = work.getContext('2d', { willReadFrequently: true });
    wctx.drawImage(bitmap, 0, 0);
    bitmap.close?.();
    decoded = {
      width: info.width,
      height: info.height,
      data: wctx.getImageData(0, 0, info.width, info.height).data,
    };
    atlasCache.set(info.image, decoded);
  }

  for (const [slotKey, rect] of Object.entries(info.slots)) {
    const [sx, sy, w, h] = rect;
    const pixels = new Uint8ClampedArray(w * h * 4);
    for (let row = 0; row < h; row++) {
      const src = ((sy + row) * decoded.width + sx) * 4;
      pixels.set(decoded.data.subarray(src, src + w * 4), row * w * 4);
    }
    const staging = guest.exports.app_sprite_staging_ptr();
    const heap = new Uint8Array(guest.exports.memory.buffer);
    heap.set(pixels, staging);
    if (!guest.exports.app_sprite_commit(Number(slotKey), w, h)) {
      throw new Error(`guest rejected sprite slot ${slotKey}`);
    }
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
    await loadAtlasWorld(index);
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

// ---------------------------------------------------------------------------
// INDEX control surface (window.lumentera)
// ---------------------------------------------------------------------------

function snapshot() {
  if (!guest) {
    return { v: 1, booting: true, running: false, started: false, demo: false };
  }
  const e = guest.exports;
  const state = {
    v: 1,
    booting: false,
    running,
    started,
    paused,
    campaignComplete,
    world: currentWorld,
    worldName: WORLDS[currentWorld].name,
    stage: currentStage,
    area: e.app_area(),
    score: e.app_score() | 0,
    lives: e.app_lives() | 0,
    complete: !!e.app_complete(),
    ticks: e.app_ticks() >>> 0,
    stateHash: e.app_state_hash() >>> 0,
    player: { x: e.app_player_x() | 0, y: e.app_player_y() | 0 },
    charges: e.app_charges() >>> 0,
    demo: demoEnabled,
    demoStopReason,
    recording,
    replaying: !!replayInputs,
  };
  return state;
}

function emitEvent(type, detail = {}) {
  try {
    window.dispatchEvent(new CustomEvent('lumentera:event', {
      detail: { v: 1, type, ...detail },
    }));
  } catch (_error) {
    // Events are best-effort; never let telemetry break the game.
  }
}

function checkEvents() {
  if (!guest) return;
  const current = snapshot();
  if (eventState) {
    const previous = eventState;
    if (current.score !== previous.score) {
      emitEvent('score', {
        score: current.score,
        delta: current.score - previous.score,
        world: current.world,
        stage: current.stage,
      });
    }
    if (current.complete && !previous.complete) {
      emitEvent('win', { ...current, reason: 'stage-complete' });
      if (demoEnabled) stopDemo('win');
    }
    if (current.lives < previous.lives) {
      const exhausted = previous.lives <= 1;
      emitEvent('lose', {
        ...current,
        reason: exhausted ? 'lives-exhausted' : 'life-lost',
      });
      if (exhausted) emitEvent('gameover', { ...current, reason: 'lives-exhausted' });
      if (exhausted && demoEnabled) stopDemo('gameover');
    }
    if (current.world !== previous.world
        || current.stage !== previous.stage
        || current.area !== previous.area) {
      emitEvent('state', current);
    }
  }
  eventState = current;
}

// Deterministic scripted input for the demo: hold right, jump on a cadence,
// and periodically fire the elemental abilities.
function demoMask() {
  const t = demoTick++;
  let mask = 2; // hold right
  if (t % 48 === 0) mask |= 8; // jump press
  if (t % 48 < 8) mask |= 4; // jump held for the arc
  if (t % 150 === 0) mask |= 64; // fire
  if (t % 210 === 60) mask |= 32; // rain
  if (t % 180 === 120) mask |= 16; // pound
  return mask;
}

function stopDemo(reason = 'api') {
  const wasActive = demoEnabled;
  demoEnabled = false;
  demoStopReason = reason;
  held.left = held.right = held.jump = held.down = held.up = false;
  for (const key of Object.keys(pressed)) pressed[key] = false;
  if (wasActive) {
    setHudMessage(reason === 'user-input' ? 'DEMO STOPPED — YOU HAVE CONTROL' : 'DEMO STOPPED', 1400);
    emitEvent('state', { ...snapshot(), demo: false, demoStopReason: reason });
  }
  return wasActive;
}

function waitForGuest(timeoutMs = 8000) {
  if (guest && running) return Promise.resolve(true);
  return new Promise((resolve) => {
    const start = performance.now();
    const timer = setInterval(() => {
      if ((guest && running) || performance.now() - start > timeoutMs) {
        clearInterval(timer);
        resolve(!!(guest && running));
      }
    }, 50);
  });
}

async function startDemo() {
  if (!(await waitForGuest())) throw new Error('lumentera: kernel not booted');
  ensureAudio();
  if (campaignComplete) {
    await startCampaignAgain();
  }
  if (!started) {
    await startGame(currentWorld);
  }
  if (paused) {
    paused = false;
    pauseEl.hidden = true;
    last = performance.now();
    accumulator = 0;
  }
  // Restart the current world/stage from a clean deterministic state so the
  // demo is repeatable and does not inherit a half-finished manual run.
  guest.exports.app_reset(0xC0FFEE);
  guest.exports.app_set_world(currentWorld);
  guest.exports.app_set_stage(currentStage);
  demoEnabled = true;
  demoTick = 0;
  demoStopReason = '';
  recording = false;
  replayInputs = null;
  replayIndex = 0;
  for (const key of Object.keys(pressed)) pressed[key] = false;
  held.left = held.right = held.jump = held.down = held.up = false;
  started = true;
  titleEl.hidden = true;
  hintEl.hidden = false;
  pauseEl.hidden = true;
  setHudMessage('DEMO RUN', 900);
  last = performance.now();
  accumulator = 0;
  eventState = snapshot();
  emitEvent('state', { ...eventState, demo: true });
  return snapshot();
}

function restart() {
  if (!guest) throw new Error('lumentera: kernel not booted');
  demoEnabled = false;
  demoStopReason = 'restart';
  held.left = held.right = held.jump = held.down = held.up = false;
  for (const key of Object.keys(pressed)) pressed[key] = false;
  resetRun();
  setHudMessage('RUN RESTARTED', 900);
  eventState = snapshot();
  emitEvent('state', eventState);
  return snapshot();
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
  if (currentWorld === WORLDS.length - 1 && currentStage === 3) {
    campaignComplete = true;
    campaignEl.hidden = false;
    return;
  }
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

async function startCampaignAgain() {
  if (!guest || worldLoading) return;
  campaignComplete = false;
  campaignEl.hidden = true;
  currentStage = 1;
  guest.exports.app_reset(0xC0FFEE);
  await setWorld(0);
  guest.exports.app_set_stage(1);
  last = performance.now();
  accumulator = 0;
  setHudMessage('EARTH 1 READY', 900);
}

async function startGame(index) {
  if (!guest || worldLoading || started) return;
  ensureAudio();
  if (index !== currentWorld) {
    await setWorld(index);
  }
  started = true;
  paused = false;
  campaignComplete = false;
  pauseEl.hidden = true;
  campaignEl.hidden = true;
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
campaignEl.addEventListener('click', () => startCampaignAgain());

window.addEventListener('keydown', (event) => {
  ensureAudio();
  if (demoEnabled) stopDemo('user-input');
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
  if (campaignComplete) {
    if (key === 'enter' || key === ' ') {
      event.preventDefault();
      startCampaignAgain();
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
  if (key === 'f3' && !event.repeat) showDebug = !showDebug;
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
  if (down && demoEnabled) stopDemo('user-input');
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
  if (demoEnabled) stopDemo('user-input');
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
  if (!COARSE && showDebug) {
    ctx.fillStyle = 'rgba(5, 12, 9, 0.74)';
    ctx.fillRect(14, H - 96, 470, 78);
    ctx.fillStyle = '#b8d8c6';
    ctx.font = '14px ui-monospace, Menlo, monospace';
    ctx.fillText(`fps ${fps.toFixed(0).padStart(3, ' ')}   tick ${exports.app_ticks()}   sim ${tickMs.toFixed(1)} ms`, 28, H - 86);
    ctx.fillText(`render ${renderMs.toFixed(2)} ms   blit ${blitMs.toFixed(2)} ms`, 28, H - 66);
    ctx.fillText(`state ${hex(exports.app_state_hash())}   fb ${hex(frameHash)}`, 28, H - 46);
    ctx.fillText(`sprites ${exports.app_sprite_count()}   world ${currentWorld}   stage ${currentStage}   area ${area}`, 28, H - 26);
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

  const tickStart = performance.now();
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
    } else if (demoEnabled) {
      mask = demoMask();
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
  tickMs = performance.now() - tickStart;

  checkEvents();

  const renderStart = performance.now();
  guest.exports.app_render();
  const renderEnd = performance.now();
  blit();
  const blitEnd = performance.now();
  renderMs = renderEnd - renderStart;
  blitMs = blitEnd - renderEnd;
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
    const indexResponse = await fetch('./atlas/index.json', { cache: 'no-store' });
    if (!indexResponse.ok) throw new Error(`atlas/index.json -> HTTP ${indexResponse.status}`);
    atlasIndex = await indexResponse.json();
    await loadAtlasWorld(0);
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
      exportTrace: () => ({
        seed: 0xC0FFEE,
        world: currentWorld,
        stage: currentStage,
        inputs: recordedInputs ? Array.from(recordedInputs) : [],
        endHash: recordedEndHash >>> 0,
      }),
      startRecording,
      stopRecording,
      startReplay,
      control: window.lumentera ? window.lumentera.control : null,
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

window.lumentera = {
  version: 1,
  control: {
    getState,
    startDemo,
    stopDemo,
    restart,
  },
};

function getState() {
  return snapshot();
}

boot();
