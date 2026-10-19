"""Rhythm check: how often generated bars put onsets on weak sixteenth notes.

In 4/4, onsets on odd sixteenth steps (the "e" and "a" of each beat) are rare in this folk
corpus. A model that ignores the metric position tends to overuse them, especially at the end
of a bar, where only short events still fit. This compares held-out test bars with bars
generated with and without the metric position.

Usage: python experiments/bar_rhythm.py [order] [bars] [--final]

Compares with validation bars while developing; --final uses the test split (see markov_order.py).
"""

import random
import sys
from collections.abc import Iterable

from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, experiment_splits
from mezzanine.generator.markov import MarkovModel

BAR_LENGTH = 4 * STEPS_PER_BEAT


def onset_steps(bar: list[Event]) -> list[int]:
    steps, step = [], 0
    for event in bar:
        steps.append(step)
        step += event.duration
    return steps


def weak_onset_rates(bars: Iterable[list[Event]]) -> tuple[float, float, float]:
    """Share of onsets on odd sixteenth steps: overall, in the first half and in the last beat."""
    onsets = [s for bar in bars for s in onset_steps(bar)]
    first_half = [s for s in onsets if s < BAR_LENGTH // 2]
    last_beat = [s for s in onsets if s >= BAR_LENGTH - STEPS_PER_BEAT]

    def rate(steps: list[int]) -> float:
        return sum(s % 2 for s in steps) / len(steps)

    return rate(onsets), rate(first_half), rate(last_beat)


def corpus_bars(melodies) -> list[list[Event]]:
    """Split melodies into bars, skipping bars crossed by a tied note."""
    bars = []
    for melody in melodies:
        bar, filled = [], 0
        for event in melody.events:
            bar.append(event)
            filled += event.duration
            if filled == BAR_LENGTH:
                bars.append(bar)
            if filled >= BAR_LENGTH:
                bar, filled = [], 0
    return bars


def generated_bars(
    model: MarkovModel, count: int, rng: random.Random, scale: frozenset[int] | None = None
) -> list[list[Event]]:
    """Generate phrases of four bars, each bar continuing the previous ones."""
    bars: list[list[Event]] = []
    while len(bars) < count:
        phrase: list[Event] = []
        for _ in range(4):
            bar = model.generate_bar(phrase, BAR_LENGTH, rng, scale)
            bars.append(bar)
            phrase += bar
    return bars[:count]


def main() -> None:
    final = "--final" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--final"]
    order = int(args[0]) if args else 1
    count = int(args[1]) if len(args) > 1 else 2000
    fit, evaluate = (
        [m for m in melodies if m.time_signature == (4, 4)] for melodies in experiment_splits(final)
    )

    print(f"Share of onsets on weak sixteenths, order {order}, {count} generated bars per model")
    print(f"{'source':>14}  {'overall':>7}  {'1st half':>8}  {'last beat':>9}")
    rows = [("test corpus" if final else "validation", corpus_bars(evaluate))]
    for metric in (False, True):
        model = MarkovModel(order, metric).fit(fit)
        rows.append(("metric" if metric else "plain", generated_bars(model, count, random.Random(0))))
    for name, bars in rows:
        overall, first_half, last_beat = weak_onset_rates(bars)
        print(f"{name:>14}  {overall:>7.1%}  {first_half:>8.1%}  {last_beat:>9.1%}")


if __name__ == "__main__":
    main()
