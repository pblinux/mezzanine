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
            position = (melody.bar_length, step % melody.bar_length)
            log_prob += math.log(model.probability(event, history, position))
            count += 1
            step += event.duration
    return math.exp(-log_prob / count)


final = "--final" in sys.argv
args = [a for a in sys.argv[1:] if a != "--final"]
max_order = int(args[0]) if args else 4
variants = [(order, metric) for order in range(max_order + 1) for metric in (False, True)]

if final:
    fit, evaluate = experiment_splits(final=True)
    print(f"Fit on development: {len(fit)} melodies | Evaluate once on test: {len(evaluate)} melodies")
    print(f"{'order':>5}  {'metric':>6}  {'test ppl':>8}")
    for order, metric in variants:
        model = MarkovModel(order, metric).fit(fit)
        print(f"{order:>5}  {'yes' if metric else 'no':>6}  {perplexity(model, evaluate):>8.2f}")
else:
    folds = cross_validation_folds()
    print(f"5-fold cross-validation over {sum(len(e) for _, e in folds)} development melodies")
    print(f"{'order':>5}  {'metric':>6}  {'fit ppl':>8}  {'eval ppl (mean ± sd)':>20}")
    for order, metric in variants:
        fit_ppl, eval_ppl = [], []
        for fit, evaluate in folds:
            model = MarkovModel(order, metric).fit(fit)
            fit_ppl.append(perplexity(model, fit))
            eval_ppl.append(perplexity(model, evaluate))
        print(
            f"{order:>5}  {'yes' if metric else 'no':>6}  {statistics.mean(fit_ppl):>8.2f}"
            f"  {statistics.mean(eval_ppl):>12.2f} ± {statistics.stdev(eval_ppl):.2f}"
        )
