"""Preliminary experiment: Markov model order vs. perplexity on the held-out test set.

Lower perplexity means the model predicts unseen melodies better. The gap between train and
test perplexity shows how much each order memorizes the training melodies. Each order is
evaluated with and without the metric position (where the event starts within the bar).

Usage: python experiments/markov_order.py [max_order]
"""

import math
import sys
from collections.abc import Sequence

from mezzanine.generator.corpus import Melody, load_corpus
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


max_order = int(sys.argv[1]) if len(sys.argv) > 1 else 4
train, test = load_corpus("train"), load_corpus("test")
print(f"Train: {len(train)} melodies | Test: {len(test)} melodies")
print(f"{'order':>5}  {'metric':>6}  {'contexts':>8}  {'train ppl':>9}  {'test ppl':>8}")
for order in range(max_order + 1):
    for metric in (False, True):
        model = MarkovModel(order, metric).fit(train)
        print(
            f"{order:>5}  {'yes' if metric else 'no':>6}  {len(model.counts[-1]):>8}"
            f"  {perplexity(model, train):>9.2f}  {perplexity(model, test):>8.2f}"
        )
