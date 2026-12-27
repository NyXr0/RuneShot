<p align="center">
  <img src="aim_trainer/assets/logo.png" alt="RuneShot Logo" width="240" />
</p>

# RuneShot

**RuneShot** is a free-to-use 3D FPS aim trainer for Windows built with Python and `pygame-ce`. Train flicking, tracking, precision, and reaction speed in an open-air 3D shooting range with a stationary center crosshair and mouse-look camera.

> **Planned Distribution:** Free-to-use Windows desktop app (with optional ad-supported free tier in future releases).

---

## Features

- **True 3D FPS Mouse-Look:** Stationary center crosshair with locked relative mouse movement (`0.07°/count × sensitivity`), configurable `sensitivity` and `FOV` (`103°` default), and 3D ray-sphere hit detection.
- **Open-Air 3D Shooting Range & AK-47 Viewmodel:** Perspective-projected concrete range with sunlit/shaded walls, cover blocks, orange 3D target spheres, and a 3D AK-47 viewmodel with recoil, muzzle flash, and aim sway.
- **Four Training Modes:**
  - **Flick (`Gridshot`):** 3 simultaneous targets; each hit spawns a replacement.
  - **Tracking (`Spheretrack`):** Hold fire while keeping the crosshair on a moving 3D sphere.
  - **Precision (`Microshot`):** Half-radius targets for micro-adjustment accuracy.
  - **Reflex:** Delayed spawns with short lifetimes to train reaction time.
- **Three Difficulty Levels:** `Easy`, `Medium`, and `Hard` (data-driven target radius, reflex lifetime, and tracking speed).
- **Hub UI & Telemetry:** Quick Play cards, Daily Challenges, personal bests, score-over-time trend chart, SQLite session/shot history, and JSON settings with live crosshair preview.
- **Testable Core Architecture:** All game rules (`aim_trainer/core/` and `aim_trainer/modes/`) are plain Python with zero Pygame imports, tested headlessly with `pytest`.

---

## Quick Start

### Requirements
- Python **3.11+**
- `pygame-ce >= 2.5.0`

### Install & Run
```powershell
pip install -r requirements.txt
python -m aim_trainer.main
```

### Run Tests
```powershell
pytest -v
```

---

## Controls

| Input | Action |
| --- | --- |
| **Mouse Move** | Rotate 3D camera (yaw / pitch) |
| **Left Click** | Fire / Hold to track |
| **C** | Start or restart current round |
| **Esc** | Pause / Resume / Back |

---

## Project Structure

```text
aim_trainer/
  main.py           # Entry point
  app.py            # 1280x720 scaled window and main loop
  core/             # Plain-Python 3D camera, target, spawner, scoring, clock, session
  modes/            # Flick, Precision, Reflex, Tracking
  services/         # SQLite storage, JSON settings, procedural audio
  ui/               # Theme, buttons, HUD, 3D range renderer, AK-47 viewmodel
  scenes/           # Menu Hub, Play, Results, Stats, Settings
  assets/           # Extracted 3D AK-47 mesh (ak47_low.json)
tests/              # Headless pytest suite for core, modes, and storage
```

---

## Roadmap

- Package standalone Windows `.exe` installer (PyInstaller / MSIX)
- Additional range maps, weapon viewmodels, and custom sensitivity profiles
- Free-to-use ad-supported Windows desktop release
