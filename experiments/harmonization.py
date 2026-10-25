"""Harmonization: which method picks chords most like a musician would?

Chords are chosen for every half-bar of unseen melodies and compared with the Nottingham
annotations (transposed to C, sevenths folded into their triad):

- always C: the most common chord, as a floor;
- chord tones: the chord whose notes sound longest in the segment (a hand-written rule);
- HMM: learns from the annotations how notes fit each chord and which chord follows which;
  "left to right" picks each segment after the previous ones without revising them (how the app
  works while a phrase grows), "Viterbi" picks the best sequence for the whole melody.

Settings: note weight (how much the notes count against chord frequencies and progressions)
and beat weight (how much more notes on a beat count).

Metrics:
- accuracy: same chord as the annotation;
- consonance: share of melody notes on a beat that belong to the chosen chord;
- changes: share of half-bar boundaries where the chord changes (annotations shown for reference).

By default, 5-fold cross-validation over the development melodies; --final fits on development
and evaluates once on test.

Usage: python experiments/harmonization.py [--final] [--style folk|pop]
"""

import statistics
from collections import Counter

import cli
from mezzanine.generator.corpus import STEPS_PER_BEAT, cross_validation_folds, experiment_splits
from mezzanine.generator.harmony import Harmonizer, bar_chords, chord_pitch_classes, sounding_pitch_classes

FOUR_FOUR = (4, 4)


def evaluate(method, harmonizer: Harmonizer, melodies, labels) -> dict[str, float]:
    correct = scored = consonant = beat_notes = changes = boundaries = 0
    for melody in melodies:
        gold = labels[melody.name]
        if not gold:
            continue
        predicted = method(harmonizer, melody)[: len(gold)]
        half = melody.bar_length // 2
        for i, (g, p) in enumerate(zip(gold, predicted)):
            if g in harmonizer.chords:
                scored += 1
                correct += g == p
            tones = set(chord_pitch_classes(p))
            for beat in range(i * half, (i + 1) * half, STEPS_PER_BEAT):
                notes = sounding_pitch_classes(melody.events, beat, beat + 1)
                beat_notes += sum(notes.values())
                consonant += sum(n for pc, n in notes.items() if pc in tones)
        changes += sum(a != b for a, b in zip(predicted, predicted[1:]))
        boundaries += max(0, len(predicted) - 1)
    return {"accuracy": correct / scored, "consonance": consonant / beat_notes, "changes": changes / boundaries}


def gold_stats(melodies, labels) -> dict[str, float]:
    changes = sum(sum(a != b for a, b in zip(g, g[1:])) for m in melodies if (g := labels[m.name]))
    boundaries = sum(len(g) - 1 for m in melodies if (g := labels[m.name]))
    return {"changes": changes / boundaries}


def chord_tones(harmonizer: Harmonizer, melody):
    def pick(segment: Counter) -> str:
        return max(harmonizer.chords, key=lambda c: (sum(segment[pc] for pc in chord_pitch_classes(c)), harmonizer._log_prior[c]))

    return [pick(s) for s in harmonizer.segments(melody.events, melody.bar_length)]


METHODS = [
    ("always C", {}, lambda h, m: ["C"] * len(h.segments(m.events, m.bar_length))),
    ("chord tones", {}, chord_tones),
    ("chord tones, beats ×2", {"beat_weight": 2}, chord_tones),
    *(
        (f"HMM {kind}, notes ×{nw}, beats ×{bw}", {"note_weight": nw, "beat_weight": bw}, method)
        for kind, method in [
            ("left to right", lambda h, m: h.continue_chords([], m.events, m.bar_length)),
            ("Viterbi", lambda h, m: h.harmonize(m.events, m.bar_length)),
        ]
        for nw in (2, 4)
        for bw in (1, 2)
    ),
]


def main() -> None:
    final, style, _ = cli.parse()
    if final:
        splits = [experiment_splits(final=True, style=style)]
        print("Fit on development, evaluate once on test")
    else:
        splits = cross_validation_folds(style=style)
        print("5-fold cross-validation over the development melodies (mean ± sd over folds)")
    splits = [([m for m in f if m.time_signature == FOUR_FOUR], [m for m in e if m.time_signature == FOUR_FOUR]) for f, e in splits]
    labels = {m.name: bar_chords(m) for _, e in splits for m in e}

    print(f"{'method':>40}  {'accuracy':>14}  {'consonance':>14}  {'changes':>14}")
    reference = [gold_stats(e, labels)["changes"] for _, e in splits]
    print(f"{'annotations':>40}  {'':>14}  {'':>14}  {statistics.mean(reference):>8.1%}")
    for label, settings, method in METHODS:
        results = [evaluate(method, Harmonizer(**settings).fit(f), e, labels) for f, e in splits]
        cells = []
        for metric in ("accuracy", "consonance", "changes"):
            values = [r[metric] for r in results]
            spread = f" ± {statistics.stdev(values):.1%}" if len(values) > 1 else ""
            cells.append(f"{statistics.mean(values):.1%}{spread}")
        print(f"{label:>40}  " + "  ".join(f"{c:>14}" for c in cells))


if __name__ == "__main__":
    main()
