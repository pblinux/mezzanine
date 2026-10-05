"""Audio output through a software synthesizer (FluidSynth)."""

import os
import sys
import time
from pathlib import Path

# On macOS, a non-Homebrew Python can't find libfluidsynth on its own;
# pyfluidsynth falls back to HOMEBREW_PREFIX, which isn't always set.
if sys.platform == "darwin" and "HOMEBREW_PREFIX" not in os.environ:
    for prefix in ("/opt/homebrew", "/usr/local"):
        if Path(prefix, "lib", "libfluidsynth.dylib").exists():
            os.environ["HOMEBREW_PREFIX"] = prefix
            break

import fluidsynth  # noqa: E402

DEFAULT_SOUNDFONT = Path(__file__).resolve().parents[2] / "data" / "soundfonts" / "GeneralUser-GS.sf2"


class Synth:
    """Real-time synthesizer with a single channel and one General MIDI instrument."""

    def __init__(self, soundfont: Path = DEFAULT_SOUNDFONT, program: int = 0, gain: float = 0.5):
        if not soundfont.exists():
            raise FileNotFoundError(
                f"SoundFont not found at {soundfont}. Run: python scripts/download_data.py"
            )
        self._fs = fluidsynth.Synth(gain=gain)
        self._fs.start(driver="coreaudio" if sys.platform == "darwin" else None)
        sfid = self._fs.sfload(str(soundfont))
        self._fs.program_select(0, sfid, 0, program)

    def note_on(self, pitch: int, velocity: int = 100) -> None:
        self._fs.noteon(0, pitch, velocity)

    def note_off(self, pitch: int) -> None:
        self._fs.noteoff(0, pitch)

    def play_note(self, pitch: int, duration: float, velocity: int = 100) -> None:
        """Play a note and block until it ends."""
        self.note_on(pitch, velocity)
        time.sleep(duration)
        self.note_off(pitch)

    def close(self) -> None:
        self._fs.delete()

    def __enter__(self) -> "Synth":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
