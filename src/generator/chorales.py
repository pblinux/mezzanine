"""Load Bach's four-part chorales (from the music21 corpus) as melodies with their harmony.

Bach's music is in the public domain; the MusicXML edition by Margaret Greentree is distributed
with music21 by her permission, so it is read from the installed music21 corpus and never
redistributed here.

- The melody is the soprano; ties are merged, the pickup bar is dropped (as with Nottingham),
  and notes crossing a bar line are split at it.
- Only chorales in 4/4 with at least four voices are used; major ones are transposed to C major
  and minor ones to A minor, like POP909.
- The chord of every half-bar is read from all the voices sounding at its start (Bach's own
  harmony), in the harmonizer's vocabulary; passing sonorities that aren't triads stay unknown.
- Bach harmonized many chorale tunes more than once. Chorales whose soprano has the same
  contour share a split, so a tune can't be in the training melodies and in the test ones.

Parsing takes a few seconds, so the melodies are cached under data/cache.
"""

import hashlib
import pickle
import re
from pathlib import Path

from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, Melody
from mezzanine.generator.harmony import chord_name

CACHE = Path(__file__).resolve().parents[2] / "data" / "cache" / "chorales.pkl"
BAR = 4 * STEPS_PER_BEAT
CONTOUR_INTERVALS = 12  # soprano intervals compared to detect the same tune


def _transposition(key) -> int:
    """Semitones moving the key to C major or A minor, choosing the smallest shift."""
    target = 9 if key.mode == "minor" else 0
    shift = (target - key.tonic.pitchClass) % 12
    return shift - 12 if shift > 6 else shift


def _tune(soprano_pitches: list[int]) -> str:
    """An id for the tune: the soprano's first intervals, so transposed harmonizations match."""
    intervals = [b - a for a, b in zip(soprano_pitches, soprano_pitches[1:])][:CONTOUR_INTERVALS]
    return hashlib.sha1(str(intervals).encode()).hexdigest()[:10]


def _load_chorale(path: Path) -> Melody | None:
    from music21 import corpus

    score = corpus.parse(path)
    signatures = score.recurse().getElementsByClass("TimeSignature")
    if not signatures or signatures[0].ratioString != "4/4" or len(score.parts) < 4:
        return None
    shift = _transposition(score.analyze("key"))

    soprano = score.parts[0].stripTies()
    measures = list(soprano.getElementsByClass("Measure"))
    if not measures:
        return None
    # Drop the pickup: the melody starts at the first full bar
    first = next((m for m in measures if m.duration.quarterLength >= 4), None)
    if first is None:
        return None
    origin = round(first.offset * STEPS_PER_BEAT)

    notes = []
    for note in soprano.flatten().notes:
        start = round(note.offset * STEPS_PER_BEAT) - origin
        if start < 0 or not hasattr(note, "pitch"):
            continue
        notes.append((start, start + max(1, round(note.duration.quarterLength * STEPS_PER_BEAT)), note.pitch.midi + shift))
    if len(notes) < 8:
        return None
    end = notes[-1][1]
    end += (-end) % BAR  # complete the last bar with a rest

    events: list[Event] = []
    position = 0
    for i, (start, stop, pitch) in enumerate(notes):
        if start > position:
            events.append(Event(None, start - position))
        stop = min(stop, notes[i + 1][0]) if i + 1 < len(notes) else stop
        if stop <= start:
            continue  # two notes on the same sixteenth: keep the later one
        # Split notes that cross a bar line, so every bar is self-contained
        while start // BAR != (stop - 1) // BAR:
            bar_end = (start // BAR + 1) * BAR
            events.append(Event(pitch, bar_end - start))
            start = bar_end
        events.append(Event(pitch, stop - start))
        position = stop
    if end > position:
        events.append(Event(None, end - position))

    # Bach's harmony: the pitch classes of every voice sounding at the start of each half-bar
    sounding = [
        (round(n.offset * STEPS_PER_BEAT) - origin, round((n.offset + n.duration.quarterLength) * STEPS_PER_BEAT) - origin, p.pitchClass)
        for part in score.parts
        for n in part.stripTies().flatten().notes
        for p in n.pitches
    ]
    chords = []
    for at in range(0, end, BAR // 2):
        pitch_classes = frozenset((pc + shift) % 12 for start, stop, pc in sounding if start <= at < stop)
        chords.append(chord_name(pitch_classes) if pitch_classes else None)

    bwv = re.sub(r"\.mxl$", "", path.name)
    return Melody(f"chorale-{_tune([p for _, _, p in notes])}#{bwv}", events, 0, BAR, (4, 4), chords)


def load_chorales() -> list[Melody]:
    """Every usable chorale, parsed once and then read from the cache."""
    import music21
    from music21 import corpus

    if CACHE.exists():
        version, melodies = pickle.loads(CACHE.read_bytes())
        if version == music21.__version__:
            return melodies
    paths = sorted(p for p in corpus.getComposer("bach") if re.fullmatch(r"bwv[\d.]+\.mxl", p.name))
    melodies = [m for m in map(_load_chorale, paths) if m is not None]
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(pickle.dumps((music21.__version__, melodies)))
    return melodies
