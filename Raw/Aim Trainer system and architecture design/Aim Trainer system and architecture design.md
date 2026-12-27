# Aim Trainer: system and architecture design

Dec 27, 2026 · @drxtr0men

## Scope and tech choices

Build a 2D desktop aim trainer in which the game rules are plain Python and Pygame only handles the window, input, drawing and sound. That split lets you test the rules without opening a window.

| Concern | Choice | Reason |
| --- | --- | --- |
| Language | Python 3.11 or newer | Dataclasses, type hints, modern standard library |
| Graphics and input | pygame-ce | Maintained community fork of Pygame, imported as `pygame` |
| History | SQLite (`sqlite3`) | Built in, easy to query for personal bests |
| Settings | JSON file | Human readable and easy to reset |
| Tests | pytest | Runs the rules with a fake clock |

Version 1 covers four game modes, three difficulty levels, a results screen and saved history. Online leaderboards, accounts and 3D aiming are left out.

## Architecture

![Diagram: Game rules stay in plain Python, apart from Pygame (architecture · layers and what calls what)](images/chart-3659c958fad5f4e7.png)

+ app.py: window, main loop, screen switching
+ scenes/ · Menu, Play, Results, Stats, Settings
+ core/ and modes/ (no Pygame) (highlighted) · Session: timer and shot log · Modes: Flick, Precision, Reflex, Tracking · Target, Spawner, Scoring
+ ui/ · HUD and crosshair · Buttons and theme
+ services/ · Storage · Settings · Audio
+ pygame-ce
+ SQLite and JSON
+ app.py: window, main loop, screen switching → scenes/
+ scenes/ → core/ and modes/ (no Pygame): clicks and time
+ scenes/ → ui/: draw
+ scenes/ → services/: save, load
+ ui/ → pygame-ce
+ services/ → SQLite and JSON

The Play screen passes clicks and time into the core, draws what the core holds, and saves the result when the round ends. The core never calls back into screens, drawing or storage.

## Game loop and screens

One loop owns time and passes work to the active screen. Each screen implements `handle_event`, `update` and `draw`.

```python
while running:
    dt = min(clock.tick(240) / 1000, 0.05)   # seconds, capped after stalls
    for event in pygame.event.get():
        scene.handle_event(event)
    scene.update(dt)
    scene.draw(screen)
    pygame.display.flip()
    scene = scene.next_scene or scene
```

- **Movement** uses `dt`, so target speed does not depend on frame rate.
- **Timing** uses `time.perf_counter()` minus paused time, never the capped `dt`.
- **Clicks** use `event.pos` from `MOUSEBUTTONDOWN`, not the cursor position read later in the frame.
- **Resolution** is a fixed 1280 × 720 with `pygame.SCALED`, so scores compare across monitors.

![Diagram: A round runs from menu to results and can restart (screen states · menu, round, pause and results)](images/chart-5121c9f87f421349.png)

+ Menu
+ Countdown
+ Playing (highlighted)
+ Results
+ Paused
+ Stats, Settings
+ Menu → Countdown: start
+ Countdown → Playing: go
+ Playing → Results: time up
+ Results → Countdown: retry
+ Results → Menu: back to menu
+ Playing → Paused: Esc
+ Paused → Playing: resume
+ Menu ↔ Stats, Settings
+ Paused → Menu: quit

Pausing freezes the round clock, so paused time never counts toward a score.

## Core classes and game modes

Every mode follows one interface, so adding a mode does not change the play screen.

```python
@dataclass
class Target:
    x: float
    y: float
    radius: float
    born_at: float
    lifetime: float | None = None
    vx: float = 0.0
    vy: float = 0.0

class GameMode(Protocol):
    targets: list[Target]
    def start(self, now: float) -> None: ...
    def update(self, dt: float, now: float, cursor: tuple[int, int], held: bool) -> None: ...
    def click(self, pos: tuple[int, int], now: float) -> ShotRecord | None: ...
    def result(self, now: float) -> SessionResult: ...
```

- `Session` holds the mode, the round timer and the list of shots.
- `Spawner` places targets inside the play area, away from the HUD and from each other.
- `ShotRecord` stores time, position, hit or miss, distance from centre and reaction time.
- `SessionResult` is the summary that gets shown and saved.

| Mode | What happens | Skill trained | Main measure |
| --- | --- | --- | --- |
| Flick | Three targets; each hit spawns a new one | Speed between targets | Hits and time per hit |
| Precision | One small target at a time | Accuracy | Accuracy and offset from centre |
| Reflex | Target appears after a random delay, then expires | Reaction | Reaction time |
| Tracking | Hold the button on a moving target | Smooth control | % of time on target |

Difficulty is data, not code. These starting values are guesses to tune by playing.

| Level | Radius (px) | Lifetime in Reflex (s) | Tracking speed (px/s) |
| --- | --- | --- | --- |
| Easy | 40 | 1.5 | 150 |
| Medium | 28 | 1.0 | 250 |
| Hard | 18 | 0.7 | 400 |

Precision mode uses half the radius shown.

## Hit detection and scoring

A click hits when its distance from the target centre is no more than the radius.

```python
def is_hit(t: Target, px: int, py: int) -> bool:
    return (px - t.x) ** 2 + (py - t.y) ** 2 <= t.radius ** 2
```

Check the newest target first, because it is drawn on top. One click can remove only one target.

| Measure | Rule |
| --- | --- |
| Accuracy | hits ÷ clicks; show 0 when there are no clicks |
| Time per hit (Flick) | Time since the previous hit, or since the start for the first |
| Reaction time (Reflex, Precision) | Time from spawn to hit |
| Time on target (Tracking) | Seconds held on target ÷ round length |
| Score per hit | 100 + up to 100 speed bonus, falling to 0 at 1 second |
| Penalty | −50 per miss or early click; score never below 0 |
| Tracking score | Percentage of time on target, 0 to 100 |

Compare personal bests only within the same mode, difficulty and round length.

⚠️ Measured reaction time includes screen and mouse delay, plus up to about a frame of timing error. Use it to track your own progress, not as a lab measurement.

## Data storage and project layout

A `Storage` class is the only code that touches files. It saves once when a round ends, so disk writes never stall play.

| Table | Columns |
| --- | --- |
| `sessions` | id, started\_at, mode, difficulty, duration\_s, score, hits, clicks, mean\_time\_ms |
| `shots` | id, session\_id, t\_ms, x, y, hit, offset\_px, reaction\_ms |

Settings (volume, crosshair style, round length) go in `settings.json`. If that file is missing or broken, load the defaults.

```text
aim_trainer/
  main.py
  app.py            # window, main loop, screen switching
  scenes/           # menu, play, results, stats, settings
  core/             # target, session, spawner, scoring, clock
  modes/            # base, flick, precision, reflex, tracking
  ui/               # hud, buttons, theme
  services/         # storage, settings, audio
  assets/           # sounds, fonts
tests/              # test_scoring, test_modes, test_storage
```

## Testing, performance and build order

Test `core/` and `modes/` with pytest by passing in the time and a seeded random generator. Cover edge hits, zero clicks, pause timing, expiry and spawn overlap.

To keep frames steady, load fonts and sounds once, pre-render each target size and cache text that rarely changes.

Build in this order, so you have something playable at every step:

1. Window, loop and one clickable target.
2. Round timer, scoring, results screen and their tests.
3. The `GameMode` interface with Flick and Reflex.
4. SQLite history and a stats screen with personal bests.
5. Precision, Tracking, difficulty levels and settings.
6. Sounds, a README with a demo GIF, and a PyInstaller build.

For a software engineering portfolio, show the tested core and explain the layer split in the README.
