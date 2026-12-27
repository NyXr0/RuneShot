"""Audio service with procedural sound effects and volume control."""

from __future__ import annotations

import array
import math

import pygame


def _synth_tone(
    freq_hz: float,
    duration_ms: int,
    sample_rate: int = 22050,
    peak: float = 0.35,
) -> pygame.mixer.Sound | None:
    """Create a short decaying sine tone in memory."""
    try:
        n_samples = max(1, int(sample_rate * duration_ms / 1000))
        buf = array.array("h", [0] * n_samples)
        for i in range(n_samples):
            env = 1.0 - (i / n_samples)
            val = math.sin(2.0 * math.pi * freq_hz * (i / sample_rate))
            buf[i] = int(32767 * peak * env * val)
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except pygame.error:
        return None


class AudioService:
    """Plays hit, miss, and countdown cue sounds."""

    def __init__(self, volume: float = 0.6) -> None:
        self._volume = max(0.0, min(1.0, volume))
        self._enabled = False
        self._sounds: dict[str, pygame.mixer.Sound | None] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._enabled = True
            self._sounds = {
                "hit": _synth_tone(880.0, 65, peak=0.35),
                "miss": _synth_tone(220.0, 90, peak=0.30),
                "tick": _synth_tone(520.0, 50, peak=0.25),
                "go": _synth_tone(1046.0, 110, peak=0.35),
            }
            self.set_volume(self._volume)
        except pygame.error:
            self._enabled = False

    def set_volume(self, volume: float) -> None:
        self._volume = max(0.0, min(1.0, volume))
        for sound in self._sounds.values():
            if sound is not None:
                sound.set_volume(self._volume)

    def play(self, name: str) -> None:
        if not self._enabled or self._volume <= 0.0:
            return
        sound = self._sounds.get(name)
        if sound is not None:
            sound.play()
