"""Tests for 3D camera, ray-sphere hit detection, scoring, clock, and 3D spawner."""

import math
import random

from aim_trainer.core.camera import Camera
from aim_trainer.core.clock import FakeClock, RoundClock
from aim_trainer.core.scoring import (
    angular_offset_deg,
    apply_miss_penalty,
    compute_accuracy,
    hit_score,
    is_ray_hit,
    tracking_score,
)
from aim_trainer.core.spawner import RangeBounds, Spawner
from aim_trainer.core.target import Target


def test_camera_rotation_and_projection():
    cam = Camera(fov_deg=90.0, sensitivity=1.0)
    assert cam.forward() == (0.0, 0.0, 1.0)

    proj = cam.project(0.0, 0.0, 10.0, 1280, 720)
    assert proj is not None
    assert math.isclose(proj[0], 640.0, abs_tol=1e-6)
    assert math.isclose(proj[1], 360.0, abs_tol=1e-6)

    # Target behind camera returns None
    assert cam.project(0.0, 0.0, -5.0, 1280, 720) is None

    # Pitch clamps at +/- 85 deg
    cam.rotate(0.0, -100000.0)
    assert math.isclose(cam.pitch_rad, math.radians(85.0), abs_tol=1e-6)


def test_ray_hit_includes_center_and_excludes_miss():
    origin = (0.0, 0.0, 0.0)
    direction = (0.0, 0.0, 1.0)
    hit_target = Target(x=0.0, y=0.0, z=10.0, radius=0.5, born_at=0.0)
    miss_target = Target(x=1.0, y=0.0, z=10.0, radius=0.5, born_at=0.0)
    behind_target = Target(x=0.0, y=0.0, z=-10.0, radius=0.5, born_at=0.0)

    assert is_ray_hit(origin, direction, hit_target)
    assert not is_ray_hit(origin, direction, miss_target)
    assert not is_ray_hit(origin, direction, behind_target)
    assert math.isclose(angular_offset_deg(origin, direction, hit_target), 0.0, abs_tol=1e-6)


def test_accuracy_and_score_rules():
    assert compute_accuracy(0, 0) == 0.0
    assert compute_accuracy(3, 4) == 0.75

    assert hit_score(0.0) == 200
    assert hit_score(0.5) == 150
    assert hit_score(1.0) == 100
    assert hit_score(2.5) == 100

    assert apply_miss_penalty(120) == 70
    assert apply_miss_penalty(30) == 0
    assert apply_miss_penalty(0) == 0

    assert tracking_score(15.0, 30.0) == 50
    assert tracking_score(40.0, 30.0) == 100
    assert tracking_score(0.0, 0.0) == 0


def test_round_clock_excludes_paused_time():
    fake = FakeClock(10.0)
    clock = RoundClock(time_fn=fake)
    assert clock.start() == 0.0

    fake.advance(5.0)
    assert clock.now() == 5.0

    clock.pause()
    fake.advance(12.0)
    assert clock.now() == 5.0

    clock.resume()
    fake.advance(3.0)
    assert clock.now() == 8.0


def test_spawner_stays_inside_3d_bounds_and_avoids_overlap():
    bounds = RangeBounds()
    spawner = Spawner(bounds=bounds, rng=random.Random(42))
    targets: list[Target] = []
    for _ in range(5):
        t = spawner.spawn(radius=0.38, now=0.0, existing=targets)
        assert bounds.min_x + t.radius <= t.x <= bounds.max_x - t.radius
        assert bounds.min_y + t.radius <= t.y <= bounds.max_y - t.radius
        assert bounds.min_z + t.radius <= t.z <= bounds.max_z - t.radius
        for other in targets:
            dist_sq = (t.x - other.x) ** 2 + (t.y - other.y) ** 2 + (t.z - other.z) ** 2
            assert dist_sq >= (t.radius + other.radius) ** 2
        targets.append(t)
