"""Order-n Markov chain over (pitch, duration) events, with backoff to shorter contexts.

A metric model also conditions on where the next event starts within the bar, so it learns
which rhythms belong on downbeats, offbeats and bar ends. A phrase-aware model also knows the
bar's role in the phrase (its last bar, the bar ending its first half, or any other bar), so it
can learn cadences.
"""

import random
from collections import Counter, defaultdict
from collections.abc import Sequence

from mezzanine.generator.corpus import Event, Melody
from mezzanine.generator.diversity import select_diverse
from mezzanine.generator.scales import in_scale

START = Event(-1, 0)  # padding before the first event of a melody

# (bar length, steps since the start of the melody), both in grid steps; melodies start on a bar line
MetricPosition = tuple[int, int]


def phrase_role(bar: int, phrase_length: int) -> str:
    """Role of a bar (0-based, from the start of the melody) in phrases of phrase_length bars."""
    bar %= phrase_length
    if bar == phrase_length - 1:
        return "end"
    if bar == phrase_length // 2 - 1:
        return "half"
    return "body"


class MarkovModel:
    def __init__(self, order: int = 2, metric: bool = False, phrase_length: int | None = None):
        if phrase_length is not None and not metric:
            raise ValueError("A phrase-aware model must also be metric")
        self.order = order
        self.metric = metric
        self.phrase_length = phrase_length
        # counts[level][context] -> next-event counts, from the shortest context to the longest.
        # Plain model: the last 0..order events. Metric model: no context at all, then the
        # metric position (with the phrase role, if phrase-aware) plus the last 0..order events.
        self.counts: list[defaultdict[tuple, Counter[Event]]] = [
            defaultdict(Counter) for _ in range(order + 1 + metric)
        ]

    def _contexts(
        self, history: Sequence[Event], position: MetricPosition | None, phrase_length: int | None = None
    ) -> list[tuple]:
        """Context keys for every level, shortest first.

        A phrase-aware model learns roles (end, half, body), not bar numbers, so it can generate
        phrases of a different length than it learned from: phrase_length overrides its own.
        """
        padded = [START] * self.order + list(history[max(0, len(history) - self.order) :])
        recent = [tuple(padded[len(padded) - k :]) if k else () for k in range(self.order + 1)]
        if not self.metric:
            return recent
        if position is None:
            raise ValueError("A metric model needs the metric position")
        bar_length, step = position
        key: tuple = (bar_length, step % bar_length)
        if self.phrase_length:
            key += (phrase_role(step // bar_length, phrase_length or self.phrase_length),)
        return [()] + [(key, *events) for events in recent]

    def fit(self, melodies: Sequence[Melody]) -> "MarkovModel":
        for melody in melodies:
            step = 0  # melodies start on a bar line
            for i, event in enumerate(melody.events):
                position = (melody.bar_length, step)
                for level, context in enumerate(self._contexts(melody.events[max(0, i - self.order) : i], position)):
                    self.counts[level][context][event] += 1
                step += event.duration
        return self

    def probability(self, event: Event, history: Sequence[Event], position: MetricPosition | None = None) -> float:
        """Witten-Bell smoothed probability of the event after the history.

        Each level interpolates its counts with the next shorter one, giving more weight to
        the shorter one when the context has been followed by many different events. Below
        the shortest level sits a uniform distribution over the training vocabulary plus one
        unseen event, so every event (including unseen ones) gets a non-zero probability.
        """
        p = 1 / (len(self.counts[0][()]) + 1)
        for level, context in enumerate(self._contexts(history, position)):
            options = self.counts[level].get(context)
            if not options:
                break  # a longer context can't have been seen if this one wasn't
            total, types = sum(options.values()), len(options)
            p = (options[event] + types * p) / (total + types)
        return p

    def distribution(
        self,
        history: Sequence[Event],
        position: MetricPosition | None = None,
        max_duration: int | None = None,
        scale: frozenset[int] | None = None,
        phrase_length: int | None = None,
        skip_levels: int = 0,
    ) -> Counter[Event]:
        """Next-event counts for the longest seen context, optionally limited by duration and scale.

        Backs off to shorter contexts when the longer one was never seen (or has no event that
        fits in the remaining time and belongs to the scale). skip_levels ignores that many of
        the most specific levels, to get more varied options than a rare context allows.
        """
        contexts = self._contexts(history, position, phrase_length)
        for level in range(len(contexts) - 1 - skip_levels, -1, -1):
            options = self.counts[level].get(contexts[level], Counter())
            if max_duration is not None or scale is not None:
                options = Counter(
                    {
                        e: c
                        for e, c in options.items()
                        if (max_duration is None or e.duration <= max_duration) and in_scale(e, scale)
                    }
                )
            if options:
                return options
        raise ValueError(f"No event in the scale fits in {max_duration} steps")

    def sample(
        self,
        history: Sequence[Event],
        rng: random.Random,
        position: MetricPosition | None = None,
        max_duration: int | None = None,
        scale: frozenset[int] | None = None,
        phrase_length: int | None = None,
        skip_levels: int = 0,
    ) -> Event:
        options = self.distribution(history, position, max_duration, scale, phrase_length, skip_levels)
        return rng.choices(list(options), weights=list(options.values()))[0]

    def generate_bar(
        self,
        history: Sequence[Event],
        bar_length: int,
        rng: random.Random,
        scale: frozenset[int] | None = None,
        phrase_length: int | None = None,
        skip_levels: int = 0,
    ) -> list[Event]:
        """Continue the history, which must end on a bar line, with events that fill exactly one bar."""
        start = sum(e.duration for e in history)
        bar: list[Event] = []
        filled = 0
        while filled < bar_length:
            position = (bar_length, start + filled)
            event = self.sample(
                [*history, *bar], rng, position, bar_length - filled, scale, phrase_length, skip_levels
            )
            bar.append(event)
            filled += event.duration
        return bar

    def candidates(
        self,
        history: Sequence[Event],
        bar_length: int,
        n: int,
        rng: random.Random,
        scale: frozenset[int] | None = None,
        phrase_length: int | None = None,
        pool: int | None = None,
        max_attempts: int = 50,
    ) -> list[list[Event]]:
        """Generate up to n distinct one-bar continuations of the history.

        With pool > n, samples that many distinct bars and keeps the n most different from
        each other (see diversity.select_diverse); otherwise keeps the first n distinct samples.
        If a rare context can't produce n distinct bars, the most specific context levels are
        skipped one at a time until it can.
        """
        target = max(n, pool or n)
        found: list[list[Event]] = []
        for skip_levels in range(len(self.counts)):
            for _ in range(max(max_attempts, target)):
                bar = self.generate_bar(history, bar_length, rng, scale, phrase_length, skip_levels)
                if bar not in found:
                    found.append(bar)
                    if len(found) == target:
                        return select_diverse(found, n)
            if len(found) >= n:
                break
        return select_diverse(found, n)
