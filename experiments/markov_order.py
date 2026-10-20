"""Preliminary experiment: Markov model order vs. perplexity on unseen melodies.

Lower perplexity means the model predicts unseen melodies better. The gap between fit and
evaluation perplexity shows how much each order memorizes the melodies it learned from. Each
order is evaluated with and without the metric position (where the event starts within the bar).

By default every variant is compared with 5-fold cross-validation over the development melodies
(train + validation), reporting mean ± standard deviation; this is where variants are chosen. A
single validation split is too small to separate close variants. With --final, models learn
from development and are evaluated once on the test split, to report the chosen model.

Usage: python experiments/markov_order.py [max_order] [--final]
"""

import math
import statistics
import sys
from collections.abc import Sequence

from mezzanine.generator.corpus import Melody, cross_validation_folds, experiment_splits
from mezzanine.generator.markov import MarkovModel


def perplexity(model: MarkovModel, melodies: Sequence[Melody]) -> float:
    log_prob, count = 0.0, 0
    for melody in melodies:
        step = 0
        for i, event in enumerate(melody.events):
            history = melody.events[max(0, i - model.order) : i]
            position = (melody.bar_length, step)
            log_prob += math.log(model.probability(event, history, position))
            count += 1
            step += event.duration
    return math.exp(-log_prob / count)


final = "--final" in sys.argv
args = [a for a in sys.argv[1:] if a != "--final"]
max_order = int(args[0]) if args else 4

# (label, model settings); the reference is the model the app currently uses
REFERENCE = "1 metric"
variants = [(f"{order} {'metric' if metric else 'plain'}", dict(order=order, metric=metric))
            for order in range(max_order + 1) for metric in (False, True)]
variants += [(f"{order} metric, phrase {length}", dict(order=order, metric=True, phrase_length=length))
             for order in (1, 2) for length in (4, 8) if order <= max_order]

if final:
    fit, evaluate = experiment_splits(final=True)
    print(f"Fit on development: {len(fit)} melodies | Evaluate once on test: {len(evaluate)} melodies")
    print(f"{'variant':>20}  {'test ppl':>8}")
    for label, settings in variants:
        model = MarkovModel(**settings).fit(fit)
        print(f"{label:>20}  {perplexity(model, evaluate):>8.2f}")
else:
    folds = cross_validation_folds()
    print(f"5-fold cross-validation over {sum(len(e) for _, e in folds)} development melodies")
    print(f"Δ: paired difference with '{REFERENCE}' (negative is better), and folds where the variant wins")
    results = {}
    for label, settings in variants:
        results[label] = [
            (perplexity(model, fit), perplexity(model, evaluate))
            for fit, evaluate in folds
            for model in [MarkovModel(**settings).fit(fit)]
        ]
    print(f"{'variant':>20}  {'fit ppl':>8}  {'eval ppl (mean ± sd)':>20}  {'Δ vs reference':>16}")
    reference = [e for _, e in results.get(REFERENCE, [])]
    for label, scores in results.items():
        fit_ppl, eval_ppl = zip(*scores)
        delta = ""
        if reference and label != REFERENCE:
            diffs = [e - r for e, r in zip(eval_ppl, reference)]
            delta = f"{statistics.mean(diffs):+.2f} ({sum(d < 0 for d in diffs)}/5)"
        print(
            f"{label:>20}  {statistics.mean(fit_ppl):>8.2f}"
            f"  {statistics.mean(eval_ppl):>12.2f} ± {statistics.stdev(eval_ppl):.2f}  {delta:>16}"
        )
