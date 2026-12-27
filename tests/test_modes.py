"""Tests for 3D Flick, Precision, Reflex, Tracking, and FPS Session."""

import random

from aim_trainer.core.camera import Camera
from aim_trainer.core.clock import FakeClock, RoundClock
from aim_trainer.core.scoring import DIFFICULTIES, Difficulty
from aim_trainer.core.session import Session
from aim_trainer.core.spawner import RangeBounds, Spawner
from aim_trainer.core.target import Target
from aim_trainer.modes.flick import FlickMode
from aim_trainer.modes.precision import PrecisionMode
from aim_trainer.modes.reflex import ReflexMode
from aim_trainer.modes.tracking import TrackingMode


def test_flick_spawns_three_and_hits_closest_along_ray():
    spawner = Spawner(bounds=RangeBounds(), rng=random.Random(1))
    mode = FlickMode(Difficulty.MEDIUM, spawner)
    mode.start(0.0)
    assert len(mode.targets) == 3

    far = Target(x=0.0, y=0.0, z=12.0, radius=0.4, born_at=0.0)
    near = Target(x=0.0, y=0.0, z=9.0, radius=0.4, born_at=0.1)
    mode.targets = [far, near]

    rec = mode.click((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), now=0.25)
    assert rec is not None and rec.hit is True
    assert far in mode.targets
    assert near not in mode.targets
    assert len(mode.targets) == 2


def test_precision_uses_half_radius():
    spawner = Spawner(bounds=RangeBounds(), rng=random.Random(2))
    mode = PrecisionMode(Difficulty.EASY, spawner)
    mode.start(0.0)
    assert len(mode.targets) == 1
    assert mode.targets[0].radius == DIFFICULTIES[Difficulty.EASY].radius * 0.5


def test_reflex_delay_expiry_and_early_click():
    spawner = Spawner(bounds=RangeBounds(), rng=random.Random(3))
    mode = ReflexMode(Difficulty.HARD, spawner, min_delay_s=0.5, max_delay_s=0.5)
    mode.start(0.0)
    assert len(mode.targets) == 0

    early = mode.click((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), now=0.2)
    assert early is not None and early.hit is False
    assert mode.score == 0

    mode.update(0.1, 0.5, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), False)
    assert len(mode.targets) == 1

    mode.update(0.1, 1.2, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), False)
    assert len(mode.targets) == 0


def test_tracking_accumulates_time_on_target_and_bounces():
    bounds = RangeBounds(min_x=-2.0, max_x=2.0, min_y=-2.0, max_y=2.0, min_z=8.0, max_z=12.0)
    spawner = Spawner(bounds=bounds, rng=random.Random(4))
    mode = TrackingMode(Difficulty.EASY, spawner)
    mode.start(0.0)

    target = mode.targets[0]
    target.x = 1.4
    target.y = 0.0
    target.z = 10.0
    target.vx = 2.0
    target.vy = 0.0
    target.vz = 0.0

    # Hits right wall (2.0 - 0.55 = 1.45) and bounces; ray (0,0,1) still intersects sphere at x=1.45?
    # Keep ray aimed at (1.45, 0, 10) normalized to verify tracking on-target accumulation:
    length = (1.45**2 + 10.0**2) ** 0.5
    ray_dir = (1.45 / length, 0.0, 10.0 / length)
    mode.update(0.1, 0.1, (0.0, 0.0, 0.0), ray_dir, held=True)
    assert target.x == 1.45
    assert target.vx < 0
    assert mode.time_on_target_s == 0.1

    # Looking away -> does not accumulate
    mode.update(0.1, 0.2, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), held=True)
    assert mode.time_on_target_s == 0.1

    res = mode.result(0.2)
    assert res.tracking_pct == 50.0
    assert res.score == 50


def test_session_mouse_look_and_pause():
    fake = FakeClock(0.0)
    clock = RoundClock(time_fn=fake)
    spawner = Spawner(bounds=RangeBounds(), rng=random.Random(5))
    cam = Camera(sensitivity=1.0)
    session = Session(FlickMode(Difficulty.MEDIUM, spawner), duration_s=10.0, clock=clock, camera=cam)
    session.start()

    session.look(100.0, 0.0)
    assert cam.yaw_rad > 0.0

    session.pause()
    yaw_when_paused = cam.yaw_rad
    session.look(100.0, 0.0)
    assert cam.yaw_rad == yaw_when_paused
    fake.advance(5.0)
    assert session.remaining_s == 10.0
    assert session.click() is None

    session.resume()
    fake.advance(10.0)
    assert session.is_finished
    res = session.result()
    assert res.clicks == 0
    assert res.accuracy == 0.0
    assert res.score == 0
