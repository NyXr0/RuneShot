"""SQLite persistence for completed sessions and shot logs."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from aim_trainer.core.scoring import SessionResult


@dataclass(frozen=True)
class SavedSession:
    """Lightweight session row returned for stats and personal-best queries."""

    id: int
    started_at: str
    mode: str
    difficulty: str
    duration_s: float
    score: int
    hits: int
    clicks: int
    mean_time_ms: float | None

    @property
    def accuracy(self) -> float:
        return (self.hits / self.clicks) if self.clicks > 0 else 0.0


class Storage:
    """Only class that reads or writes the SQLite history database."""

    def __init__(self, db_path: Path | str = "aim_trainer.db") -> None:
        self.db_path = Path(db_path)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _ensure_schema(self) -> None:
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    duration_s REAL NOT NULL,
                    score INTEGER NOT NULL,
                    hits INTEGER NOT NULL,
                    clicks INTEGER NOT NULL,
                    mean_time_ms REAL
                );

                CREATE TABLE IF NOT EXISTS shots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                    t_ms INTEGER NOT NULL,
                    x INTEGER NOT NULL,
                    y INTEGER NOT NULL,
                    hit INTEGER NOT NULL,
                    offset_px REAL NOT NULL,
                    reaction_ms INTEGER
                );
                """
            )

    def save_session(self, result: SessionResult) -> int:
        """Save a completed SessionResult and its shots in a single transaction."""
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO sessions (
                    started_at, mode, difficulty, duration_s,
                    score, hits, clicks, mean_time_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.started_at,
                    result.mode,
                    result.difficulty,
                    result.duration_s,
                    result.score,
                    result.hits,
                    result.clicks,
                    result.mean_time_ms,
                ),
            )
            session_id = int(cur.lastrowid)
            if result.shots:
                conn.executemany(
                    """
                    INSERT INTO shots (
                        session_id, t_ms, x, y, hit, offset_px, reaction_ms
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            session_id,
                            s.t_ms,
                            s.x,
                            s.y,
                            1 if s.hit else 0,
                            s.offset_px,
                            s.reaction_ms,
                        )
                        for s in result.shots
                    ],
                )
            return session_id

    def personal_best(
        self, mode: str, difficulty: str, duration_s: float
    ) -> SavedSession | None:
        """Return the highest-scoring session for the exact mode, difficulty, and duration."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, started_at, mode, difficulty, duration_s,
                       score, hits, clicks, mean_time_ms
                FROM sessions
                WHERE mode = ? AND difficulty = ? AND ABS(duration_s - ?) < 0.01
                ORDER BY score DESC, id DESC
                LIMIT 1
                """,
                (mode, difficulty, duration_s),
            ).fetchone()
        return self._row_to_session(row) if row else None

    def recent_sessions(self, limit: int = 12) -> list[SavedSession]:
        """Return the most recent sessions newest-first."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, started_at, mode, difficulty, duration_s,
                       score, hits, clicks, mean_time_ms
                FROM sessions
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_session(r) for r in rows]

    def all_personal_bests(self, duration_s: float | None = None) -> list[SavedSession]:
        """Return the best score per (mode, difficulty, duration_s) bucket."""
        with self._connect() as conn:
            if duration_s is not None:
                rows = conn.execute(
                    """
                    SELECT s.id, s.started_at, s.mode, s.difficulty, s.duration_s,
                           s.score, s.hits, s.clicks, s.mean_time_ms
                    FROM sessions s
                    INNER JOIN (
                        SELECT mode, difficulty, duration_s, MAX(score) AS max_score
                        FROM sessions
                        WHERE ABS(duration_s - ?) < 0.01
                        GROUP BY mode, difficulty, duration_s
                    ) best
                      ON s.mode = best.mode
                     AND s.difficulty = best.difficulty
                     AND ABS(s.duration_s - best.duration_s) < 0.01
                     AND s.score = best.max_score
                    GROUP BY s.mode, s.difficulty, s.duration_s
                    ORDER BY s.mode, s.difficulty
                    """,
                    (duration_s,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT s.id, s.started_at, s.mode, s.difficulty, s.duration_s,
                           s.score, s.hits, s.clicks, s.mean_time_ms
                    FROM sessions s
                    INNER JOIN (
                        SELECT mode, difficulty, duration_s, MAX(score) AS max_score
                        FROM sessions
                        GROUP BY mode, difficulty, duration_s
                    ) best
                      ON s.mode = best.mode
                     AND s.difficulty = best.difficulty
                     AND s.duration_s = best.duration_s
                     AND s.score = best.max_score
                    GROUP BY s.mode, s.difficulty, s.duration_s
                    ORDER BY s.mode, s.difficulty, s.duration_s
                    """
                ).fetchall()
        return [self._row_to_session(r) for r in rows]

    @staticmethod
    def _row_to_session(row: sqlite3.Row) -> SavedSession:
        return SavedSession(
            id=row["id"],
            started_at=row["started_at"],
            mode=row["mode"],
            difficulty=row["difficulty"],
            duration_s=row["duration_s"],
            score=row["score"],
            hits=row["hits"],
            clicks=row["clicks"],
            mean_time_ms=row["mean_time_ms"],
        )
