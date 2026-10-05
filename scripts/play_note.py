"""First audio output test: play a MIDI note with FluidSynth.

Usage: python scripts/play_note.py [pitch] [duration_in_seconds]
"""

import sys

from mezzanine.audio.synth import Synth

pitch = int(sys.argv[1]) if len(sys.argv) > 1 else 60  # Middle C
duration = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0

with Synth() as synth:
    print(f"Playing MIDI note {pitch} for {duration}s")
    synth.play_note(pitch, duration)
