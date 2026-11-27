"""Load POP909 pop-song melodies as the same (pitch, duration) events as the Nottingham corpus.

POP909 (Wang et al., ISMIR 2020, MIT license) has a performed MELODY track, beat annotations
(with 4/4 downbeats), chord annotations and the key. The loader:

- quantizes the melody to a sixteenth-note grid using the annotated beats, not a fixed tempo;
- keeps only 4/4 stretches, and splits songs into segments at instrumental breaks (2 or more
  bars without melody), each starting on a bar line;
- transposes major songs to C major and minor songs to A minor (the same notes as C major), so
  scales and the rest of the pipeline work unchanged;
- labels every half-bar with its annotated chord, in the harmonizer's vocabulary: inversions
  are dropped, sevenths fold into their triad, and suspended chords are approximated by the
  major triad of their root.

Every segment of a song shares the song's split (see corpus.split_of), so a chorus can't be in
the training melodies while its repetition is in the test ones.
"""

from pathlib import Path

import numpy as np
import pretty_midi

from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, Melody

POP909_DIR = Path(__file__).resolve().parents[2] / "data" / "corpus" / "pop909"

BEATS_PER_BAR = 4
BAR = BEATS_PER_BAR * STEPS_PER_BEAT
MIN_SEGMENT_BARS = 4
BREAK_BARS = 2  # this many bars without melody end a segment

_PITCH_CLASSES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
_QUALITY = {"maj": "", "7": "", "maj7": "", "maj6": "", "6": "", "9": "", "maj9": "", "sus2": "", "sus4": "",
            "sus4(b7)": "", "sus4(b7,9)": "", "min": "m", "min7": "m", "min6": "m", "min9": "m", "minmaj7": "m",
            "dim": "dim", "dim7": "dim", "hdim7": "dim"}


def pitch_class(name: str) -> int:
    """C, C#, Db, ... → 0..11."""
    pc = _PITCH_CLASSES[name[0]]
    for accidental in name[1:]:
        pc += {"#": 1, "b": -1}[accidental]
    return pc % 12


def transposition(key: str) -> int:
    """Semitones moving a "Gb:maj" / "E:min" key to C major or A minor, choosing the smallest shift."""
    tonic, mode = key.split(":")
    target = 9 if mode.startswith("min") else 0
    shift = (target - pitch_class(tonic)) % 12
    return shift - 12 if shift > 6 else shift


def chord_label(label: str, shift: int) -> str | None:
    """A POP909 chord label ("C#:min7/b7") in the harmonizer's vocabulary, transposed; None if unknown."""
    if ":" not in label:
        return None  # "N": no chord
    root, quality = label.split(":")
    quality = quality.split("/")[0]  # drop the inversion
    if quality not in _QUALITY:
        return None
    return _NOTE_NAMES[(pitch_class(root) + shift) % 12] + _QUALITY[quality]


def load_song(song_dir: Path) -> list[Melody]:
    """The 4/4 melody segments of one song, with their chords per half-bar."""
    song = song_dir.name
    beats = np.loadtxt(song_dir / "beat_midi.txt", ndmin=2)
    beat_times = beats[:, 0]
    downbeats = np.flatnonzero(beats[:, 2] == 1)
    shift = transposition((song_dir / "key_audio.txt").read_text().split()[2])
    chords = [line.split() for line in (song_dir / "chord_midi.txt").read_text().splitlines() if line.strip()]

    midi = pretty_midi.PrettyMIDI(str(song_dir / f"{song}.mid"))
    melody_track = next(i for i in midi.instruments if i.name == "MELODY")
    notes = sorted(melody_track.notes, key=lambda n: n.start)
    beat_index = np.arange(len(beat_times))

    def to_step(seconds: float) -> int:
        """Seconds to sixteenth-note steps, following the annotated beats (tempo may drift)."""
        return int(round(float(np.interp(seconds, beat_times, beat_index)) * STEPS_PER_BEAT))

    quantized = []
    for note in notes:
        onset = to_step(note.start)
        if quantized and quantized[-1][0] == onset:
            continue  # two notes on the same sixteenth: keep the first
        quantized.append((onset, max(onset + 1, to_step(note.end)), note.pitch + shift))

    # Bars of exactly four beats, as (first step, chord at each half-bar)
    bars = []
    for first, second in zip(downbeats, downbeats[1:]):
        if second - first == BEATS_PER_BAR:
            halves = [beat_times[first], beat_times[first + 2]]
            labels = []
            for t in halves:
                active = next((c for c in chords if float(c[0]) <= t < float(c[1])), None)
                labels.append(chord_label(active[2], shift) if active else None)
            bars.append((int(first) * STEPS_PER_BEAT, labels))

    # Group consecutive bars into segments, split at meter changes and instrumental breaks
    def bar_notes(start: int) -> list[tuple[int, int, int]]:
        """Quantized notes that start in the bar beginning at this step."""
        return [n for n in quantized if start <= n[0] < start + BAR]

    segments: list[list[tuple[int, list]]] = [[]]
    empty_run = 0
    for i, (start, labels) in enumerate(bars):
        contiguous = i > 0 and start == bars[i - 1][0] + BAR
        if not contiguous and segments[-1]:
            segments.append([])
        if bar_notes(start):
            empty_run = 0
        else:
            empty_run += 1
            if empty_run >= BREAK_BARS and segments[-1]:
                segments.append([])
                continue
        segments[-1].append((start, labels))

    melodies = []
    for segment in segments:
        while segment and not bar_notes(segment[-1][0]):
            segment.pop()  # trailing empty bars
        while segment and not bar_notes(segment[0][0]):
            segment.pop(0)  # leading empty bars
        if len(segment) < MIN_SEGMENT_BARS:
            continue
        origin, end = segment[0][0], segment[-1][0] + BAR
        inside = [n for n in quantized if origin <= n[0] < end]
        events: list[Event] = []
        position = origin
        for i, (onset, off, pitch) in enumerate(inside):
            if onset > position:
                events.append(Event(None, onset - position))
            next_onset = inside[i + 1][0] if i + 1 < len(inside) else end
            bar_end = origin + ((onset - origin) // BAR + 1) * BAR
            stop = min(off, next_onset, bar_end)  # notes don't cross bar lines or overlap
            if 0 < next_onset - stop <= 1 and next_onset <= bar_end:
                stop = next_onset  # close tiny gaps left by detached playing
            events.append(Event(pitch, stop - onset))
            position = stop
        if end > position:
            events.append(Event(None, end - position))
        labels = [label for _, bar_labels in segment for label in bar_labels]
        melodies.append(Melody(f"pop909-{song}#{len(melodies)}", events, 0, BAR, (4, 4), labels))
    return melodies
