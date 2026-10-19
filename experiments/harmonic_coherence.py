"""Harmonic coherence of generated bars, compared with unseen melodies (validation, or test with --final).

Metrics, all computed per bar in 4/4 (melodies are transposed to C):
- in key: share of notes in the C major scale.
- stable on strong beats: share of notes starting on beats 1 and 3 that belong to the tonic
  triad (C, E, G).
- stepwise: share of melodic intervals of at most a whole tone; leaps: share above a fifth.
- pitch-class overlap: histogram intersection with the test melodies' pitch classes
  (1 means the same distribution).

These follow common practice for evaluating symbolic music generation: compare simple musical
statistics of generated and real music instead of judging single outputs.

Usage: python experiments/harmonic_coherence.py [order] [bars] [--final]
"""

import random
import sys
from collections import Counter

from bar_rhythm import STEPS_PER_BEAT, corpus_bars, generated_bars, onset_steps

from mezzanine.generator.corpus import Event, experiment_splits
from mezzanine.generator.markov import MarkovModel
from mezzanine.generator.scales import SCALES

MAJOR = SCALES["major"]
TONIC_TRIAD = {0, 4, 7}
STRONG_BEATS = {0, 2 * STEPS_PER_BEAT}  # beats 1 and 3 of a 4/4 bar


def pitch_class_histogram(bars: list[list[Event]]) -> dict[int, float]:
    counts = Counter(e.pitch % 12 for bar in bars for e in bar if e.pitch is not None)
    total = sum(counts.values())
    return {pc: counts[pc] / total for pc in range(12)}


def coherence(bars: list[list[Event]], reference: dict[int, float]) -> dict[str, float]:
    notes = [e for bar in bars for e in bar if e.pitch is not None]
    strong = [
        e for bar in bars for e, step in zip(bar, onset_steps(bar)) if step in STRONG_BEATS and e.pitch is not None
    ]
    intervals = []
    for bar in bars:
        pitches = [e.pitch for e in bar if e.pitch is not None]
        intervals += [abs(b - a) for a, b in zip(pitches, pitches[1:])]
    histogram = pitch_class_histogram(bars)
    return {
        "in key": sum(e.pitch % 12 in MAJOR for e in notes) / len(notes),
        "stable strong": sum(e.pitch % 12 in TONIC_TRIAD for e in strong) / len(strong),
        "stepwise": sum(i <= 2 for i in intervals) / len(intervals),
        "leaps": sum(i > 7 for i in intervals) / len(intervals),
        "pc overlap": sum(min(histogram[pc], reference[pc]) for pc in range(12)),
    }


def main() -> None:
    final = "--final" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--final"]
    order = int(args[0]) if args else 1
    count = int(args[1]) if len(args) > 1 else 2000
    fit, evaluate = (
        [m for m in melodies if m.time_signature == (4, 4)] for melodies in experiment_splits(final)
    )
    real_bars = corpus_bars(evaluate)
    reference = pitch_class_histogram(real_bars)

    model = MarkovModel(order, metric=True).fit(fit)
    baseline = MarkovModel(0, metric=False).fit(fit)  # note frequencies only, no context
    rows = [
        ("test corpus" if final else "validation", real_bars),
        ("no context", generated_bars(baseline, count, random.Random(0))),
        *((f"order {order}, {name}", generated_bars(model, count, random.Random(0), scale)) for name, scale in SCALES.items()),
    ]

    print(f"Harmonic coherence, {count} generated bars per model ({len(real_bars)} real bars)")
    names = list(coherence(real_bars, reference))
    print(f"{'source':>22}  " + "  ".join(f"{n:>13}" for n in names))
    for source, bars in rows:
        values = coherence(bars, reference)
        print(f"{source:>22}  " + "  ".join(f"{values[n]:>13.1%}" for n in names))


if __name__ == "__main__":
    main()
