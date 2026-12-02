# Browser Preview

Lumentera runs in the browser through [Pygbag](https://pygame-web.github.io/) 0.9.3
targeting Python 3.14. The desktop entry point is unchanged.

## Setup

```bash
python3.14 -m venv .venv-web
./.venv-web/bin/python -m pip install "pygbag==0.9.3" "pygame-ce==2.5.7"
```

## Build

```bash
./.venv-web/bin/python tools/build_web.py
```

`tools/build_web.py` stages a web-only asset tree under `build/lumentera` and runs
Pygbag. Desktop assets in `assets/` are never modified. The staging step:

- copies only the sprites the loaders reference (skips legacy backups, generated
  previews, source sheets, and unused alternate hero frame sets);
- downscales the 3D hero animation frames from 512x512 to 256x256;
- ships `web/lumentera.tmpl` and a local `web/browserfs.min.js`.

Output: `build/lumentera/build/web/` (index.html, `lumentera.tar.gz`, `.apk`).

## Serve

```bash
./.venv-web/bin/python tools/serve_web.py
```

Open <http://localhost:9000/lumentera/>.

The preview is mounted at a `/lumentera/` subpath so GitHub Pages path mistakes
show up locally. Pygbag 0.9.3 rewrites its package CDN to `http://localhost:8000`
when the page is served from `http://localhost:8*`, so the script defaults to
port 9000.

## Notes

- Pygbag 0.9.3's stock template points at a CDN `browserfs.min.js` that returns
  404. `web/lumentera.tmpl` is the stock template with that reference replaced by
  a local script.
- The browser audio context needs one click/keypress before procedural sound
  starts, which matches normal browser autoplay rules.
- Procedural effects are generated at the mixer's actual sample rate
  (`pygame.mixer.get_init()`). The web mixer opens at 48 kHz even though the
  desktop pre-init asks for 22.05 kHz; generating at a fixed 22.05 kHz made the
  browser play every effect ~2.18x too fast.
- Current archive size is ~75 MB (`lumentera.tar.gz`), dominated by hero
  animation frames. A 10 fps frame profile and/or sprite atlases are the next
  size win if this moves toward public deployment.

## Verified

Desktop launch and the browser build both run. A headless Chromium pass covered:
title menu, options (Invincible, starting magic, debug overlay, sound), world
select, level start, movement and jumping, element abilities (F9 debug unlock,
fire, rain), mute (`M`), pipe entry and exit, level completion, and progression
to the next world. No page or console errors were reported. The debug overlay
reports the live mixer configuration (rate, channels, mute state).
