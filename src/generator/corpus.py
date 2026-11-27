"""Load the Nottingham melodies as sequences of (pitch, duration) events.

Every melody is transposed so its tonic is C, and timing is quantized to a sixteenth-note
grid. A fixed, hash-based split assigns each melody to train, validation or test:

- train: fits the models compared during development;
- validation: compares those models and picks variants;
- test: held out until the end, to report the chosen model once.

"development" (train + validation) fits the final model, the one the app uses.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pretty_midi

MELODY_DIR = Path(__file__).resolve().parents[2] / "data" / "corpus" / "nottingham" / "melody"

STEPS_PER_BEAT = 4  # sixteenth-note grid, with the quarter note as the beat
TEST_FRACTION = 0.15
VALIDATION_FRACTION = 0.15
SPLITS = ("train", "validation", "test", "development", "all")
STYLES = ("folk", "pop", "chorale")  # Nottingham, POP909, Bach chorales


@dataclass(frozen=True)
class Event:
    """A note or a rest: the unit the models learn and generate."""

    pitch: int | None  # MIDI pitch, or None for a rest
    duration: int  # in grid steps


@dataclass
class Melody:
    """A monophonic melody from a corpus, transposed to C and starting on a bar line."""

    name: str
    events: list[Event]
    start: int  # grid step of the first event, always on a bar line (the corpus aligns bars to step 0)
    bar_length: int  # in grid steps
    time_signature: tuple[int, int]
    chords: list[str | None] | None = None  # annotated chord per half-bar, when the corpus brings them inline


def _source(name: str) -> str:
    """The piece a melody comes from: segments of one song ("pop909-001#2") share its split."""
    return name.split("#")[0]


def split_of(name: str) -> str:
    """Assign a melody to "train", "validation" or "test", stable across runs and machines."""
    bucket = int(hashlib.md5(_source(name).encode()).hexdigest(), 16) % 100
    if bucket < TEST_FRACTION * 100:
        return "test"
    if bucket < (TEST_FRACTION + VALIDATION_FRACTION) * 100:
        return "validation"
    return "train"


def transposition_to_c(key_number: int) -> int:
    """Semitones that move the key's tonic to C, choosing the smallest shift."""
    shift = -(key_number % 12)
    return shift + 12 if shift < -5 else shift


def load_melody(path: Path) -> Melody:
    """A Nottingham MIDI file as a melody on the sixteenth-note grid, in C, without its pickup."""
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


def in_split(name: str, split: str) -> bool:
    """Whether a melody belongs to a split; "development" is train plus validation, "all" everything."""
    if split not in SPLITS:
        raise ValueError(f"Unknown split: {split}")
    if split == "all":
        return True
    if split == "development":
        return split_of(name) != "test"
    return split_of(name) == split


def load_corpus(split: str = "train", melody_dir: Path = MELODY_DIR, style: str = "folk") -> list[Melody]:
    """Load the melodies of one split (see SPLITS) of one style (see STYLES)."""
    if style == "pop":
        from mezzanine.generator.pop909 import POP909_DIR, load_song

        songs = sorted(d for d in POP909_DIR.iterdir() if d.is_dir() and in_split(f"pop909-{d.name}", split))
        return [melody for song in songs for melody in load_song(song)]
    if style == "chorale":
        from mezzanine.generator.chorales import load_chorales

        return [m for m in load_chorales() if in_split(m.name, split)]
    if style != "folk":
        raise ValueError(f"Unknown style: {style}")
    return [load_melody(p) for p in sorted(melody_dir.glob("*.mid")) if in_split(p.stem, split)]


def fold_of(name: str, folds: int) -> int:
    """Cross-validation fold of a melody, stable across runs and machines."""
    return int(hashlib.sha1(_source(name).encode()).hexdigest(), 16) % folds


def cross_validation_folds(folds: int = 5, style: str = "folk") -> list[tuple[list[Melody], list[Melody]]]:
    """(fit, evaluate) pairs over the development melodies; the test split is never touched."""
    development = load_corpus("development", style=style)
    return [
        ([m for m in development if fold_of(m.name, folds) != k], [m for m in development if fold_of(m.name, folds) == k])
        for k in range(folds)
    ]


def experiment_splits(final: bool, style: str = "folk") -> tuple[list[Melody], list[Melody]]:
    """(fit, evaluate) melodies: train and validation while developing, development and test at the end."""
    if final:
        return load_corpus("development", style=style), load_corpus("test", style=style)
    return load_corpus("train", style=style), load_corpus("validation", style=style)
