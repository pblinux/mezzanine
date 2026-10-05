"""Load the Nottingham melodies as sequences of (pitch, duration) events.

Every melody is transposed so its tonic is C, and timing is quantized to a sixteenth-note
grid. A fixed, hash-based split keeps a held-out test set apart from the training data.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pretty_midi

MELODY_DIR = Path(__file__).resolve().parents[2] / "data" / "corpus" / "nottingham" / "melody"

STEPS_PER_BEAT = 4  # sixteenth-note grid, with the quarter note as the beat
TEST_FRACTION = 0.15


@dataclass(frozen=True)
class Event:
    pitch: int | None  # MIDI pitch, or None for a rest
    duration: int  # in grid steps


@dataclass
class Melody:
    name: str
    events: list[Event]
    start: int  # grid step of the first event, always on a bar line (the corpus aligns bars to step 0)
    bar_length: int  # in grid steps
    time_signature: tuple[int, int]


def is_test(name: str) -> bool:
    """Assign a melody to the held-out test set, stable across runs and machines."""
    bucket = int(hashlib.md5(name.encode()).hexdigest(), 16) % 100
    return bucket < TEST_FRACTION * 100


def transposition_to_c(key_number: int) -> int:
    """Semitones that move the key's tonic to C, choosing the smallest shift."""
    shift = -(key_number % 12)
    return shift + 12 if shift < -5 else shift


def load_melody(path: Path) -> Melody:
    midi = pretty_midi.PrettyMIDI(str(path))
    step = 60 / midi.get_tempo_changes()[1][0] / STEPS_PER_BEAT
    # A few tunes modulate or change meter; the opening key and meter define the tune
    shift = transposition_to_c(midi.key_signature_changes[0].key_number) if midi.key_signature_changes else 0
    ts = midi.time_signature_changes[0]
    bar_length = ts.numerator * STEPS_PER_BEAT * 4 // ts.denominator

    notes = sorted(midi.instruments[0].notes, key=lambda n: n.start)
    onsets = [round(n.start / step) for n in notes]
    ends = [round(n.end / step) for n in notes]

    events: list[Event] = []
    for i, note in enumerate(notes):
        # Overlapping (legato) notes are cut at the next onset
        end = min(ends[i], onsets[i + 1]) if i + 1 < len(notes) else ends[i]
        if end > onsets[i]:
            events.append(Event(note.pitch + shift, end - onsets[i]))
        if i + 1 < len(notes) and onsets[i + 1] > end:
            events.append(Event(None, onsets[i + 1] - end))

    # Drop the pickup so every melody starts on a downbeat (in this corpus pickups always
    # end exactly on the first bar line)
    start = onsets[0]
    first_bar = -(-start // bar_length) * bar_length
    while start < first_bar:
        start += events.pop(0).duration

    return Melody(path.stem, events, start, bar_length, (ts.numerator, ts.denominator))


def load_corpus(split: str = "train", melody_dir: Path = MELODY_DIR) -> list[Melody]:
    """Load the "train", "test" or "all" melodies."""
    if split not in ("train", "test", "all"):
        raise ValueError(f"Unknown split: {split}")
    paths = sorted(melody_dir.glob("*.mid"))
    if split != "all":
        paths = [p for p in paths if is_test(p.stem) == (split == "test")]
    return [load_melody(p) for p in paths]
