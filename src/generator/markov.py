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


SMOOTHINGS = ("witten-bell", "kneser-ney")
SAMPLINGS = ("backoff", "smoothed")


class MarkovModel:
    """A Markov chain that generates melodies one event at a time, from counts learned on a corpus.

    Probabilities are smoothed (Witten-Bell or Kneser-Ney) so unseen contexts back off to shorter
    ones; candidates() builds the options of a round.
    """

    def __init__(
        self,
        order: int = 2,
        metric: bool = False,
        phrase_length: int | None = None,
        smoothing: str = "witten-bell",
        sampling: str = "backoff",
    ):
        """smoothing sets the probabilities (see probability); sampling sets how bars are generated:
        "backoff" draws from the counts of the longest context seen, "smoothed" from the smoothed
        probabilities of every event, so it can also play events never seen in that context."""
        if phrase_length is not None and not metric:
            raise ValueError("A phrase-aware model must also be metric")
        if smoothing not in SMOOTHINGS or sampling not in SAMPLINGS:
            raise ValueError(f"smoothing must be one of {SMOOTHINGS} and sampling one of {SAMPLINGS}")
        self.order = order
        self.metric = metric
        self.phrase_length = phrase_length
        self.smoothing = smoothing
        self.sampling = sampling
        # Kneser-Ney: lower levels count in how many distinct longer contexts an event follows
        self._continuations: list[defaultdict[tuple, Counter[Event]]] = []
        self._discounts: list[float] = []
        self._smoothed_cache: dict[tuple, dict[Event, float]] = {}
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
        """Count every event after each of its contexts, at every level; returns the model."""
        for melody in melodies:
            step = 0  # melodies start on a bar line
            for i, event in enumerate(melody.events):
                position = (melody.bar_length, step)
                for level, context in enumerate(self._contexts(melody.events[max(0, i - self.order) : i], position)):
                    self.counts[level][context][event] += 1
                step += event.duration
        self._smoothed_cache.clear()
        if self.smoothing == "kneser-ney":
            self._prepare_kneser_ney()
        return self

    def _parent(self, level: int, context: tuple) -> tuple:
        """The context one level shorter: drops the oldest event (or the position, last)."""
        if not self.metric:
            return context[1:]
        return () if level == 1 else (context[0], *context[2:])

    def _prepare_kneser_ney(self) -> None:
        top = len(self.counts) - 1
        self._continuations = [defaultdict(Counter) for _ in self.counts]
        for level in range(top, 0, -1):
            for context, events in self.counts[level].items():
                for event in events:
                    self._continuations[level - 1][self._parent(level, context)][event] += 1
        # One absolute discount per level, from how many pairs were seen once or twice (Ney et al.)
        self._discounts = []
        for level in range(top + 1):
            table = self.counts[level] if level == top else self._continuations[level]
            seen = Counter(n for events in table.values() for n in events.values())
            once, twice = seen[1], seen[2]
            self._discounts.append(min(0.95, max(0.05, once / (once + 2 * twice))) if once else 0.5)

    def _table(self, level: int) -> dict[tuple, Counter[Event]]:
        """Counts used at a level: Kneser-Ney uses continuation counts below the top."""
        if self.smoothing == "kneser-ney" and level < len(self.counts) - 1:
            return self._continuations[level]
        return self.counts[level]

    def _smoothed(self, contexts: tuple[tuple, ...]) -> dict[Event, float]:
        """The smoothed distribution over every event of the vocabulary (plus none unseen)."""
        cached = self._smoothed_cache.get(contexts)
        if cached is not None:
            return cached
        vocabulary = self.counts[0][()]
        p = dict.fromkeys(vocabulary, 1 / (len(vocabulary) + 1))
        for level, context in enumerate(contexts):
            options = self._table(level).get(context)
            if not options:
                break
            total, types = sum(options.values()), len(options)
            if self.smoothing == "kneser-ney":
                discount = self._discounts[level]
                keep = discount * types / total
                p = {e: max(options.get(e, 0) - discount, 0) / total + keep * q for e, q in p.items()}
            else:
                p = {e: (options.get(e, 0) + types * q) / (total + types) for e, q in p.items()}
        self._smoothed_cache[contexts] = p
        return p

    def probability(self, event: Event, history: Sequence[Event], position: MetricPosition | None = None) -> float:
        """Smoothed probability of the event after the history.

        Each level interpolates its counts with the next shorter one. Below the shortest level
        sits a uniform distribution over the training vocabulary plus one unseen event, so every
        event (including unseen ones) gets a non-zero probability.

        - Witten-Bell gives the shorter level more weight when the context has been followed by
          many different events.
        - Interpolated Kneser-Ney subtracts a fixed discount from every count and hands that
          mass to the shorter level, which counts how many distinct contexts an event follows
          rather than how often it occurs.
        """
        p = 1 / (len(self.counts[0][()]) + 1)
        for level, context in enumerate(self._contexts(history, position)):
            options = self._table(level).get(context)
            if not options:
                break  # a longer context can't have been seen if this one wasn't
            total, types = sum(options.values()), len(options)
            if self.smoothing == "kneser-ney":
                discount = self._discounts[level]
                p = max(options[event] - discount, 0) / total + discount * types / total * p
            else:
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
        if self.sampling == "smoothed":
            weights = {
                e: w
                for e, w in self._smoothed(tuple(contexts)).items()
                if (max_duration is None or e.duration <= max_duration) and in_scale(e, scale)
            }
            if weights:
                return Counter(weights)
            raise ValueError(f"No event in the scale fits in {max_duration} steps")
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
        """Draw the next event after history, within max_duration steps and the scale."""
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
