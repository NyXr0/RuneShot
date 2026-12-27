"""Tests for SQLite Storage and JSON SettingsService."""

from aim_trainer.core.scoring import SessionResult, ShotRecord
from aim_trainer.services.settings import Settings, SettingsService
from aim_trainer.services.storage import Storage


def test_storage_saves_sessions_shots_and_personal_bests(tmp_path):
    db_path = tmp_path / "history.db"
    storage = Storage(db_path)

    r1 = SessionResult(
        mode="flick",
        difficulty="medium",
        duration_s=30.0,
        score=1200,
        hits=8,
        clicks=10,
        accuracy=0.8,
        mean_time_ms=420.0,
        shots=[ShotRecord(t_ms=500, x=200, y=300, hit=True, offset_px=4.2, reaction_ms=420)],
        started_at="2026-12-27T10:00:00+00:00",
    )
    r2 = SessionResult(
        mode="flick",
        difficulty="medium",
        duration_s=30.0,
        score=1650,
        hits=11,
        clicks=12,
        accuracy=11 / 12,
        mean_time_ms=360.0,
        shots=[],
        started_at="2026-12-27T10:05:00+00:00",
    )
    r3_other_len = SessionResult(
        mode="flick",
        difficulty="medium",
        duration_s=60.0,
        score=2900,
        hits=20,
        clicks=22,
        accuracy=20 / 22,
        mean_time_ms=390.0,
        shots=[],
        started_at="2026-12-27T10:10:00+00:00",
    )

    storage.save_session(r1)
    storage.save_session(r2)
    storage.save_session(r3_other_len)

    pb_30 = storage.personal_best("flick", "medium", 30.0)
    assert pb_30 is not None
    assert pb_30.score == 1650

    pb_60 = storage.personal_best("flick", "medium", 60.0)
    assert pb_60 is not None
    assert pb_60.score == 2900

    recent = storage.recent_sessions(limit=2)
    assert len(recent) == 2
    assert recent[0].score == 2900


def test_settings_service_handles_missing_corrupt_and_valid(tmp_path):
    path = tmp_path / "settings.json"
    svc = SettingsService(path)

    # Missing file -> defaults
    assert svc.load() == Settings()

    # Corrupt file -> defaults
    path.write_text("{not valid json", encoding="utf-8")
    assert svc.load() == Settings()

    # Save & reload normalized values
    svc.save(Settings(volume=0.8, crosshair_style="dot", round_length_s=60))
    loaded = svc.load()
    assert loaded == Settings(volume=0.8, crosshair_style="dot", round_length_s=60)
