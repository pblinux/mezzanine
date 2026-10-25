"""Generation settings: how the model samples, with which smoothing and context.

The app's model draws each event from the counts of the longest context it has seen ("backoff").
Drawing from the smoothed distribution instead also gives a chance to events never seen in that
context. This compares both, with Witten-Bell and Kneser-Ney smoothing and several orders, on
generated phrases: rhythm (bar_rhythm.py), harmonic coherence (harmonic_coherence.py), diversity
of the options in a round (candidate_diversity.py), and copying: the share of generated pairs of
consecutive bars found verbatim in the training melodies (high = memorizing, not generating).

Usage: python experiments/sampling.py [bars] [--final] [--style folk|pop|chorale]
"""

import itertools
import random
import statistics

import cli
from bar_rhythm import BAR_LENGTH, corpus_bars, generated_bars, weak_onset_rates
from harmonic_coherence import coherence, pitch_class_histogram

from mezzanine.generator.corpus import experiment_splits
from mezzanine.generator.diversity import bar_distance
from mezzanine.generator.markov import MarkovModel

VARIANTS = [
    ("1 phrase, backoff (app)", dict(order=1, metric=True, phrase_length=8)),
    ("1 phrase, smoothed WB", dict(order=1, metric=True, phrase_length=8, sampling="smoothed")),
    ("1 phrase, smoothed KN", dict(order=1, metric=True, phrase_length=8, smoothing="kneser-ney", sampling="smoothed")),
    ("1, backoff", dict(order=1, metric=True)),
    ("2, backoff", dict(order=2, metric=True)),
    ("2, smoothed KN", dict(order=2, metric=True, smoothing="kneser-ney", sampling="smoothed")),
    ("3, smoothed KN", dict(order=3, metric=True, smoothing="kneser-ney", sampling="smoothed")),
]


def copied_bar_pairs(phrases: list[list[list]], training) -> float:
    """Share of consecutive generated bar pairs that appear verbatim in the training melodies."""
    from phrase_cadence import real_phrases

    seen = set()
    for phrase in real_phrases(training):
        for a, b in zip(phrase, phrase[1:]):
            seen.add((tuple(a), tuple(b)))
    pairs = [(tuple(a), tuple(b)) for phrase in phrases for a, b in zip(phrase, phrase[1:])]
    return sum(p in seen for p in pairs) / len(pairs)


def option_diversity(model: MarkovModel, phrases, rounds: int) -> tuple[float, float]:
    """Mean minimum distance between 3 options, and share of rounds with a near-duplicate pair."""
    rng, picker = random.Random(0), random.Random(42)
    minimums = []
    for _ in range(rounds):
        history = [e for bar in picker.choice(phrases)[: picker.randint(0, 3)] for e in bar]
        options = model.candidates(history, BAR_LENGTH, 3, rng, phrase_length=4, pool=6)
        minimums.append(min(bar_distance(a, b) for a, b in itertools.combinations(options, 2)))
    return statistics.mean(minimums), sum(m < 0.2 for m in minimums) / len(minimums)


def main() -> None:
    from phrase_cadence import real_phrases

    final, style, args = cli.parse()
    count = int(args[0]) if args else 1000
    fit, evaluate = ([m for m in ms if m.time_signature == (4, 4)] for ms in experiment_splits(final, style))
    real = corpus_bars(evaluate)
    reference = pitch_class_histogram(real)
    phrases = real_phrases(evaluate)

    names = list(coherence(real, reference))
    print(f"{style}: {count} generated bars per variant (all metric: position in the bar)")
    header = f"{'variant':>24}  {'weak 16ths':>10}  " + "  ".join(f"{n:>13}" for n in names)
    print(header + f"  {'min option dist':>15}  {'near dup':>8}  {'copied':>7}")
    rate = weak_onset_rates(real)[0]
    values = coherence(real, reference)
    print(f"{'real':>24}  {rate:>10.1%}  " + "  ".join(f"{values[n]:>13.1%}" for n in names))
    for label, settings in VARIANTS:
        model = MarkovModel(**settings).fit(fit)
        bars = generated_bars(model, count, random.Random(0))
        values = coherence(bars, reference)
        distance, near = option_diversity(model, phrases, 200)
        copied = copied_bar_pairs([bars[i : i + 4] for i in range(0, len(bars), 4)], fit)
        print(
            f"{label:>24}  {weak_onset_rates(bars)[0]:>10.1%}  "
            + "  ".join(f"{values[n]:>13.1%}" for n in names)
            + f"  {distance:>15.2f}  {near:>8.1%}  {copied:>7.1%}"
        )


if __name__ == "__main__":
    main()
