<p align="center">
  <img src="aim_trainer/assets/logo.png" alt="RuneShot Logo" width="220" />
</p>

<h1 align="center">RuneShot</h1>

<p align="center">
  <strong>A fast, free-to-use 3D FPS desktop aim trainer for Windows built with Python and <code>pygame-ce</code>.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Engine-pygame--ce-10B981" alt="pygame-ce" />
  <img src="https://img.shields.io/badge/Platform-Windows%20x64-0078D6?logo=windows&logoColor=white" alt="Windows" />
  <img src="https://img.shields.io/github/v/release/NyXr0/RuneShot?color=2563EB" alt="GitHub Release" />
</p>

---

## Overview

**RuneShot** brings a focused 3D first-person shooting range to Windows. Your crosshair stays fixed at the center of the screen while relative mouse movement rotates the 3D camera—matching the feel of competitive tactical shooters like Valorant.

> **Distribution Plan:** RuneShot is built as a free-to-use Windows desktop application, with an optional ad-supported free model planned for future public releases.

---

## Key Features

- **True 3D FPS Mouse-Look:** Stationary center crosshair with locked relative mouse input (`0.07°/count × sensitivity`), configurable `sensitivity` and `FOV` (`103°` default), and exact 3D ray-sphere hit detection.
- **Open-Air 3D Shooting Range:** Perspective-projected concrete arena with sunlit/shaded walls, cover blocks, and depth-sorted 3D target spheres.
- **3D AK-47 Viewmodel:** First-person AK-47 rendered from an extracted 3D mesh (`ak47_low.json`) with directional + Blinn-Phong metallic shading, recoil kick, muzzle flash, and aim sway.
- **Four Training Modes & Three Difficulties:** `Flick (Gridshot)`, `Tracking (Spheretrack)`, `Precision (Microshot)`, and `Reflex`, each tunable across `Easy`, `Medium`, and `Hard`.
- **Hub Dashboard & Telemetry:** Quick Play cards, Daily Challenges, personal bests, score-over-time trend chart, SQLite session/shot history, and JSON settings with live crosshair preview.
- **Standalone Windows Executable:** Bundled via PyInstaller (`RuneShot.exe`) with automatic `%LOCALAPPDATA%\RuneShot` persistence for settings and stats.

---

## Game Modes

| Mode | Focus | Mechanics | Primary Metric |
| --- | --- | --- | --- |
| **Flick (`Gridshot`)** | Target switching speed | 3 simultaneous spheres; each hit spawns a replacement | Hits & time per hit |
| **Tracking (`Spheretrack`)** | Smooth cursor control | Hold fire while keeping the crosshair on a moving 3D sphere | % of time on target |
| **Precision (`Microshot`)** | Micro-adjustment accuracy | Single half-radius sphere at a time | Accuracy & angular offset |
| **Reflex** | Reaction speed | Delayed spawns with short difficulty-scaled lifetimes | Reaction time (ms) |

---

## Architecture

RuneShot separates **plain-Python game rules** (`core/` and `modes/`, zero `pygame` imports) from **rendering, input, and persistence** (`ui/`, `scenes/`, `services/`). This keeps the simulation deterministic and headlessly testable with `pytest`.

<p align="center">
  <img src="Aim%20Trainer%20system%20and%20architecture%20design/images/chart-3659c958fad5f4e7.png" alt="RuneShot Layer Architecture" width="760" />
</p>

```mermaid
flowchart TD
    Main["main.py / app.py (1280x720 Scaled Loop)"] --> Scenes["scenes/ (Menu Hub, Play, Results, Stats, Settings)"]
    Scenes --> Core["core/ & modes/ (Plain Python: Camera, Ray Hit, Spawner, Session)"]
    Scenes --> UI["ui/ (renderer3d.py, viewmodel.py, hud.py, theme.py)"]
    Scenes --> Services["services/ (SQLite Storage, JSON Settings, Audio)"]
    UI --> Pygame["pygame-ce"]
    Services --> Disk["SQLite & JSON (%LOCALAPPDATA%\\RuneShot)"]
```

### Project Layout

```text
aim_trainer/
  main.py           # Entry point
  app.py            # Window setup, icon loading, 240 Hz scaled game loop
  paths.py          # Dev and PyInstaller (_MEIPASS / %LOCALAPPDATA%) path resolution
  core/             # Plain-Python 3D camera, target, spawner, scoring, clock, session
  modes/            # Flick, Precision, Reflex, Tracking
  services/         # SQLite storage, JSON settings, procedural audio
  ui/               # Theme, buttons, HUD, 3D range renderer, 3D AK-47 viewmodel
  scenes/           # Menu Hub, Play, Results, Stats, Settings
  assets/           # logo.png, runeshot.ico, ak47_low.json
scripts/
  build_exe.ps1     # Local Windows PyInstaller build script
tests/              # Headless pytest suite (core, modes, storage)
```

---

## Getting Started

### Option 1 — Download Windows Executable
Download the latest `RuneShot.exe` directly from the [GitHub Releases](https://github.com/NyXr0/RuneShot/releases) page and double-click to run.

### Option 2 — Run from Source
Requires **Python 3.11+**.

```powershell
git clone https://github.com/NyXr0/RuneShot.git
cd RuneShot
pip install -r requirements.txt
python -m aim_trainer.main
```

### Run Unit Tests
```powershell
pytest -v
```

### Build Windows `.exe` Locally
```powershell
pip install pyinstaller
.\scripts\build_exe.ps1
# Output: dist\RuneShot.exe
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

## Roadmap

- Automated Windows `.exe` releases via GitHub Actions (`v*` tags)
- Additional 3D range maps and selectable weapon viewmodels
- Custom sensitivity converter presets (Valorant, CS2, Apex)
- Free-to-use ad-supported Windows desktop distribution

---

## License

Copyright (c) 2026 Inayat Ali (`NyXr0`). **All Rights Reserved — Freeware (No Modifications / No Derivatives).**

You are permitted to download and run unmodified copies of **RuneShot** for personal use. Modifying the code/assets or distributing derivative works is not permitted. See [LICENSE](LICENSE) for full terms.
