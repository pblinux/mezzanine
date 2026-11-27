"""Audio output through a software synthesizer (FluidSynth)."""

import sys
import time
from pathlib import Path

import fluidsynth  # found on macOS thanks to the package's __init__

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
        """Start a note; it sounds until note_off."""
        self._fs.noteon(0, pitch, velocity)

    def note_off(self, pitch: int) -> None:
        """Release a note."""
        self._fs.noteoff(0, pitch)

    def play_note(self, pitch: int, duration: float, velocity: int = 100) -> None:
        """Play a note and block until it ends."""
        self.note_on(pitch, velocity)
        time.sleep(duration)
        self.note_off(pitch)

    def close(self) -> None:
        """Stop the audio driver and free the synthesizer."""
        self._fs.delete()

    def __enter__(self) -> "Synth":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
