"""Export a phrase as a MIDI file or rendered audio, so the person can take their music home."""

import io
import wave
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pretty_midi

from mezzanine.audio.synth import DEFAULT_SOUNDFONT
from mezzanine.generator.corpus import Event

# Same instruments as the web interface
MELODY_PROGRAM = 0  # Acoustic Grand Piano
CHORD_PROGRAM = 48  # String Ensemble 1
MELODY_VELOCITY = 100
CHORD_VELOCITY = 45
SAMPLE_RATE = 44_100


def phrase_to_midi(
    events: Sequence[Event],
    chords: Sequence[Sequence[int]],
    bpm: float,
    steps_per_beat: int,
    steps_per_chord: int,
) -> pretty_midi.PrettyMIDI:
    """A melody track and, if there are chords (MIDI pitches, one chord per steps_per_chord), a chord track."""
    seconds_per_step = 60 / bpm / steps_per_beat
    midi = pretty_midi.PrettyMIDI(initial_tempo=bpm)
    midi.time_signature_changes.append(pretty_midi.TimeSignature(4, 4, 0))

    melody = pretty_midi.Instrument(MELODY_PROGRAM, name="Melody")
    step = 0
    for event in events:
        if event.pitch is not None:
            start, end = step * seconds_per_step, (step + event.duration) * seconds_per_step
            melody.notes.append(pretty_midi.Note(MELODY_VELOCITY, event.pitch, start, end))
        step += event.duration
    midi.instruments.append(melody)

    if chords:
        accompaniment = pretty_midi.Instrument(CHORD_PROGRAM, name="Chords")
        for i, pitches in enumerate(chords):
            start, end = i * steps_per_chord * seconds_per_step, (i + 1) * steps_per_chord * seconds_per_step
            accompaniment.notes += [pretty_midi.Note(CHORD_VELOCITY, p, start, end) for p in pitches]
        midi.instruments.append(accompaniment)
    return midi


def midi_bytes(midi: pretty_midi.PrettyMIDI) -> bytes:
    buffer = io.BytesIO()
    midi.write(buffer)
    return buffer.getvalue()


def wav_bytes(midi: pretty_midi.PrettyMIDI, soundfont: Path = DEFAULT_SOUNDFONT) -> bytes:
    """Render with FluidSynth and the app's SoundFont, as 16-bit mono WAV."""
    audio = midi.fluidsynth(fs=SAMPLE_RATE, synthesizer=str(soundfont))  # normalized to [-1, 1]
    samples = (np.clip(audio, -1, 1) * 0.9 * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(samples.tobytes())
    return buffer.getvalue()
