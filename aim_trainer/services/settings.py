"""JSON-backed user settings with safe fallback to defaults."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

VALID_CROSSHAIRS = ("cross", "dot", "circle")
VALID_ROUND_LENGTHS = (15, 30, 60)


@dataclass
class Settings:
    """User preferences persisted in settings.json."""

    volume: float = 0.6
    crosshair_style: str = "cross"
    round_length_s: int = 30
    sensitivity: float = 0.5
    fov_deg: float = 103.0

    def normalized(self) -> Settings:
        vol = max(0.0, min(1.0, float(self.volume)))
        style = (
            self.crosshair_style
            if self.crosshair_style in VALID_CROSSHAIRS
            else "cross"
        )
        length = (
            int(self.round_length_s)
            if int(self.round_length_s) in VALID_ROUND_LENGTHS
            else 30
        )
        sens = max(0.05, min(3.0, float(self.sensitivity)))
        fov = max(70.0, min(120.0, float(self.fov_deg)))
        return Settings(
            volume=vol,
            crosshair_style=style,
            round_length_s=length,
            sensitivity=round(sens, 2),
            fov_deg=round(fov, 1),
        )


class SettingsService:
    """Loads and saves Settings to a JSON file."""

    def __init__(self, path: Path | str = "settings.json") -> None:
        self.path = Path(path)

    def load(self) -> Settings:
        """Load settings from disk, returning defaults if missing or corrupt."""
        if not self.path.exists():
            return Settings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return Settings()
            defaults = Settings()
            return Settings(
                volume=raw.get("volume", defaults.volume),
                crosshair_style=raw.get("crosshair_style", defaults.crosshair_style),
                round_length_s=raw.get("round_length_s", defaults.round_length_s),
                sensitivity=raw.get("sensitivity", defaults.sensitivity),
                fov_deg=raw.get("fov_deg", defaults.fov_deg),
            ).normalized()
        except (OSError, ValueError, TypeError):
            return Settings()

    def save(self, settings: Settings) -> None:
        """Persist normalized settings to disk."""
        clean = settings.normalized()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(asdict(clean), indent=2) + "\n",
            encoding="utf-8",
        )
