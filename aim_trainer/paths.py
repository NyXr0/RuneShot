"""Resource and user-data path helpers supporting both dev and PyInstaller builds."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def resource_path(relative: str) -> Path:
    """Resolve an asset path in dev mode or inside a PyInstaller bundle."""
    base = getattr(sys, "_MEIPASS", None)
    if base is not None:
        return Path(base) / "aim_trainer" / relative
    return Path(__file__).resolve().parent / relative


def user_data_dir() -> Path:
    """Return writable directory for settings.json and aim_trainer.db."""
    if getattr(sys, "frozen", False):
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else Path.home()
        d = base / "RuneShot"
        d.mkdir(parents=True, exist_ok=True)
        return d
    return Path.cwd()
