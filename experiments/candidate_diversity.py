"""Candidate diversity: are the options in a round really different from each other?

Simulates rounds from unseen melodies (the person has already chosen 0–3 of their bars) and
generates 3 candidates with the app's model, either keeping the first distinct samples or
sampling a larger pool and keeping the 3 most different (diversity.select_diverse).

Diversity: mean and minimum pairwise distance between the 3 candidates (0 = identical,
1 = nothing in common), and the share of rounds with a near-duplicate pair (distance < 0.2).
Quality: the coherence metrics of harmonic_coherence.py over all candidates, next to the real
melodies, to check that diversity doesn't come from odd outliers.

Usage: python experiments/candidate_diversity.py [rounds] [--final]
"""

import itertools
import random
import statistics
import sys

from bar_rhythm import BAR_LENGTH
from harmonic_coherence import coherence, pitch_class_histogram
from phrase_cadence import real_phrases

from mezzanine.generator.corpus import experiment_splits
from mezzanine.generator.diversity import bar_distance
from mezzanine.generator.markov import MarkovModel

CANDIDATES = 3
POOLS = [None, 6, 12, 24]


def main() -> None:
    final = "--final" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--final"]
    rounds = int(args[0]) if args else 300
    fit, evaluate = ([m for m in ms if m.time_signature == (4, 4)] for ms in experiment_splits(final))
    model = MarkovModel(1, metric=True, phrase_length=8).fit(fit)

    phrases = real_phrases(evaluate)
    real_bars = [bar for phrase in phrases for bar in phrase]
    reference = pitch_class_histogram(real_bars)
    picker = random.Random(42)
    histories = []
    for _ in range(rounds):
        phrase = picker.choice(phrases)
        histories.append([e for bar in phrase[: picker.randint(0, 3)] for e in bar])

    names = list(coherence(real_bars, reference))
    print(f"{rounds} simulated rounds, {CANDIDATES} candidates each, order 1 metric + phrase model")
    header = f"{'pool':>8}  {'mean dist':>9}  {'min dist':>8}  {'near dup':>8}  " + "  ".join(f"{n:>13}" for n in names)
    print(header)
    real = coherence(real_bars, reference)
    print(f"{'real':>8}  {'':>9}  {'':>8}  {'':>8}  " + "  ".join(f"{real[n]:>13.1%}" for n in names))
    for pool in POOLS:
        rng = random.Random(0)
        means, mins, bars = [], [], []
        for history in histories:
            options = model.candidates(history, BAR_LENGTH, CANDIDATES, rng, phrase_length=4, pool=pool)
            distances = [bar_distance(a, b) for a, b in itertools.combinations(options, 2)]
            means.append(statistics.mean(distances))
            mins.append(min(distances))
            bars += options
        values = coherence(bars, reference)
        near = sum(m < 0.2 for m in mins) / len(mins)
        print(
            f"{pool or 'none':>8}  {statistics.mean(means):>9.2f}  {statistics.mean(mins):>8.2f}  {near:>8.1%}  "
            + "  ".join(f"{values[n]:>13.1%}" for n in names)
        )


if __name__ == "__main__":
    main()
