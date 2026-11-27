"""Harmonize a melody with chords learned from the Nottingham chord annotations.

A hidden Markov model over half-bar segments (in this corpus the chord changes mid-bar in about
a third of the bars):

- emissions: how much each pitch class sounds over each chord (weighted by how long it sounds);
- transitions: which chord tends to follow which.

Everything is transposed to C, like the melodies. Chords are named by root and triad quality
(sevenths are folded into their triad: G7 is G).
"""

import math
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

import pretty_midi

from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, Melody, transposition_to_c

CHORDS_DIR = Path(__file__).resolve().parents[2] / "data" / "corpus" / "nottingham" / "chords"

NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
TRIADS = {"": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6)}
# Pitch-class sets that fold into a triad: sevenths and sixths keep their root and quality
_SHAPES = {
    frozenset({0, 4, 7}): "",
    frozenset({0, 4, 7, 10}): "",
    frozenset({0, 4, 7, 11}): "",
    frozenset({0, 4, 7, 9}): "",
    frozenset({0, 3, 7}): "m",
    frozenset({0, 3, 7, 10}): "m",
    frozenset({0, 3, 6}): "dim",
    frozenset({0, 3, 6, 10}): "dim",
}


def chord_name(pitch_classes: frozenset[int]) -> str | None:
    """Name of a chord from the pitch classes it sounds, or None if it isn't a known shape."""
    for root in range(12):
        quality = _SHAPES.get(frozenset((p - root) % 12 for p in pitch_classes))
        if quality is not None:
            return NOTE_NAMES[root] + quality
    return None


def chord_pitch_classes(name: str) -> tuple[int, ...]:
    """Pitch classes of a major, minor or diminished triad by name, root first (e.g. "Am" -> A, C, E)."""
    for quality in ("dim", "m", ""):
        if quality == "" or name.endswith(quality):
            root = name[: len(name) - len(quality)] if quality else name
            if root in NOTE_NAMES:
                return tuple((NOTE_NAMES.index(root) + i) % 12 for i in TRIADS[quality])
    raise ValueError(f"Unknown chord: {name}")


def sounding_pitch_classes(events: Sequence[Event], start: int, end: int, beat_weight: float = 1.0) -> Counter[int]:
    """How long each pitch class sounds between start and end (steps from the events' start).

    Steps on a beat count beat_weight times: chord tones tend to fall on beats, passing notes
    between them.
    """
    counts: Counter[int] = Counter()
    step = 0
    for event in events:
        if event.pitch is not None:
            for t in range(max(start, step), min(end, step + event.duration)):
                counts[event.pitch % 12] += beat_weight if t % STEPS_PER_BEAT == 0 else 1
        step += event.duration
    return counts


def bar_chords(melody: Melody, chords_dir: Path = CHORDS_DIR) -> list[str | None] | None:
    """The annotated chord of every half-bar of a melody (None where unknown), or None without annotations."""
    if melody.chords is not None:
        return melody.chords  # corpora like POP909 bring them with the melody
    path = chords_dir / f"{melody.name}.mid"
    if not path.exists():
        return None
    midi = pretty_midi.PrettyMIDI(str(path))
    step = 60 / midi.get_tempo_changes()[1][0] / STEPS_PER_BEAT
    shift = transposition_to_c(midi.key_signature_changes[0].key_number) if midi.key_signature_changes else 0
    notes = [(round(n.start / step), round(n.end / step), (n.pitch + shift) % 12) for n in midi.instruments[0].notes]
    half = melody.bar_length // 2
    total = sum(e.duration for e in melody.events)
    labels = []
    for offset in range(0, total - total % half, half):
        at = melody.start + offset  # the melody's events start at its first bar line
        pitch_classes = frozenset(pc for start, end, pc in notes if start <= at < end)
        labels.append(chord_name(pitch_classes) if pitch_classes else None)
    return labels


class Harmonizer:
    """HMM harmonizer over half-bar segments."""

    def __init__(self, min_share: float = 0.005, note_weight: float = 1.0, beat_weight: float = 1.0):
        self.min_share = min_share  # chords rarer than this in training are left out of the vocabulary
        # How much the notes count against chord frequencies and progressions. A half-bar's grid
        # steps are not independent evidence, so note log-likelihoods are averaged per step and
        # scaled by this weight (chosen with cross-validation, see experiments/harmonization.py).
        self.note_weight = note_weight
        self.beat_weight = beat_weight
        self.chords: list[str] = []
        self._log_prior: dict[str, float] = {}
        self._log_initial: dict[str, float] = {}
        self._log_transition: dict[str, dict[str, float]] = {}
        self._log_emission: dict[str, list[float]] = {}

    def fit(self, melodies: Sequence[Melody], chords_dir: Path = CHORDS_DIR) -> "Harmonizer":
        """Learn from melodies with chord annotations (melodies without them are skipped)."""
        sequences = []
        for melody in melodies:
            labels = bar_chords(melody, chords_dir)
            if labels:
                segments = self.segments(melody.events, melody.bar_length)[: len(labels)]
                sequences.append(list(zip(labels, segments)))
        return self.fit_labeled(sequences)

    def fit_labeled(self, sequences: Sequence[Sequence[tuple[str | None, Counter[int]]]]) -> "Harmonizer":
        """Learn from sequences of (annotated chord, sounding pitch classes) per half-bar."""
        frequency = Counter(label for sequence in sequences for label, _ in sequence if label)
        total = sum(frequency.values())
        self.chords = sorted(c for c, n in frequency.items() if n / total >= self.min_share)
        known = set(self.chords)

        initial: Counter[str] = Counter()
        transitions: defaultdict[str, Counter[str]] = defaultdict(Counter)
        emissions: defaultdict[str, Counter[int]] = defaultdict(Counter)
        for sequence in sequences:
            previous = None
            for label, segment in sequence:
                if label not in known:
                    previous = None
                    continue
                if previous is None:
                    initial[label] += 1
                else:
                    transitions[previous][label] += 1
                emissions[label].update(segment)
                previous = label

        # Add-one smoothing everywhere, so nothing is impossible
        n = len(self.chords)
        known_total = sum(frequency[c] for c in self.chords)
        self._log_prior = {c: math.log(frequency[c] / known_total) for c in self.chords}
        self._log_initial = {c: math.log((initial[c] + 1) / (sum(initial.values()) + n)) for c in self.chords}
        self._log_transition = {
            a: {b: math.log((transitions[a][b] + 1) / (sum(transitions[a].values()) + n)) for b in self.chords}
            for a in self.chords
        }
        self._log_emission = {
            c: [math.log((emissions[c][pc] + 1) / (sum(emissions[c].values()) + 12)) for pc in range(12)]
            for c in self.chords
        }
        return self

    def _emission(self, chord: str, segment: Counter[int]) -> float:
        total = sum(segment.values())
        if not total:
            return 0.0  # only rests: the progression decides
        return self.note_weight * sum(steps * self._log_emission[chord][pc] for pc, steps in segment.items()) / total

    def segments(self, events: Sequence[Event], bar_length: int) -> list[Counter[int]]:
        """Sounding pitch classes of each complete half-bar, weighted by duration (and beats)."""
        half = bar_length // 2
        total = sum(e.duration for e in events)
        return [
            sounding_pitch_classes(events, start, start + half, self.beat_weight)
            for start in range(0, total - total % half, half)
        ]

    def harmonize(self, events: Sequence[Event], bar_length: int) -> list[str]:
        """Most likely chord of every half-bar for the whole melody (Viterbi)."""
        segments = self.segments(events, bar_length)
        if not segments:
            return []
        scores = {c: self._log_initial[c] + self._emission(c, segments[0]) for c in self.chords}
        back: list[dict[str, str]] = []
        for segment in segments[1:]:
            step_back, new_scores = {}, {}
            for c in self.chords:
                best = max(self.chords, key=lambda p: scores[p] + self._log_transition[p][c])
                step_back[c] = best
                new_scores[c] = scores[best] + self._log_transition[best][c] + self._emission(c, segment)
            back.append(step_back)
            scores = new_scores
        path = [max(scores, key=scores.get)]
        for step_back in reversed(back):
            path.append(step_back[path[-1]])
        return path[::-1]

    def continue_chords(self, previous: Sequence[str], bar: Sequence[Event], bar_length: int) -> list[str]:
        """Chords for a new bar after already chosen ones, without changing those (left to right)."""
        chords = []
        last = previous[-1] if previous else None
        for segment in self.segments(bar, bar_length):
            def score(c: str) -> float:
                prior = self._log_initial[c] if last is None else self._log_transition[last][c]
                return prior + self._emission(c, segment)

            last = max(self.chords, key=score)
            chords.append(last)
        return chords


def voicing(chord: str) -> list[int]:
    """MIDI pitches to play a chord under the melody: the root as bass, the triad around G3."""
    pitch_classes = chord_pitch_classes(chord)
    bass = 36 + pitch_classes[0]  # C2 to B2
    upper = sorted(52 + (pc - 52) % 12 for pc in pitch_classes)  # E3 to D#4
    return [bass, *upper]
