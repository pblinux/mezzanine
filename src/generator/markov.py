"""Order-n Markov chain over (pitch, duration) events, with backoff to shorter contexts."""

import random
from collections import Counter, defaultdict
from collections.abc import Sequence

from mezzanine.generator.corpus import Event, Melody

START = Event(-1, 0)  # padding before the first event of a melody


class MarkovModel:
    def __init__(self, order: int = 2):
        self.order = order
        # counts[k][context of length k] -> next-event counts, for every k from 0 to order
        self.counts: list[defaultdict[tuple[Event, ...], Counter[Event]]] = [
            defaultdict(Counter) for _ in range(order + 1)
        ]

    def fit(self, melodies: Sequence[Melody]) -> "MarkovModel":
        for melody in melodies:
            padded = [START] * self.order + melody.events
            for i in range(self.order, len(padded)):
                for k in range(self.order + 1):
                    self.counts[k][tuple(padded[i - k : i])][padded[i]] += 1
        return self

    def probability(self, event: Event, context: Sequence[Event]) -> float:
        """Witten-Bell smoothed probability of the event after the context.

        Each order interpolates its counts with the next shorter order, giving more weight to
        the shorter one when the context has been followed by many different events. Below
        order 0 sits a uniform distribution over the training vocabulary plus one unseen event,
        so every event (including unseen ones) gets a non-zero probability.
        """
        p = 1 / (len(self.counts[0][()]) + 1)
        padded = [START] * self.order + list(context)
        for k in range(self.order + 1):
            options = self.counts[k].get(tuple(padded[len(padded) - k :]))
            if not options:
                break  # a longer context can't have been seen if this one wasn't
            total, types = sum(options.values()), len(options)
            p = (options[event] + types * p) / (total + types)
        return p

    def distribution(self, context: Sequence[Event], max_duration: int | None = None) -> Counter[Event]:
        """Next-event counts for the longest seen context, optionally limited by duration.

        Backs off to shorter contexts when the longer one was never seen (or has no event
        short enough to fit).
        """
        padded = [START] * self.order + list(context)
        for k in range(self.order, -1, -1):
            options = self.counts[k].get(tuple(padded[len(padded) - k :]), Counter())
            if max_duration is not None:
                options = Counter({e: c for e, c in options.items() if e.duration <= max_duration})
            if options:
                return options
        raise ValueError(f"No event fits in {max_duration} steps")

    def sample(self, context: Sequence[Event], rng: random.Random, max_duration: int | None = None) -> Event:
        options = self.distribution(context, max_duration)
        return rng.choices(list(options), weights=list(options.values()))[0]

    def generate_bar(self, context: Sequence[Event], bar_length: int, rng: random.Random) -> list[Event]:
        """Continue the context with events that fill exactly one bar."""
        bar: list[Event] = []
        remaining = bar_length
        while remaining > 0:
            event = self.sample([*context, *bar], rng, max_duration=remaining)
            bar.append(event)
            remaining -= event.duration
        return bar

    def candidates(
        self, context: Sequence[Event], bar_length: int, n: int, rng: random.Random, max_attempts: int = 50
    ) -> list[list[Event]]:
        """Generate up to n distinct one-bar continuations of the context."""
        found: list[list[Event]] = []
        for _ in range(max_attempts):
            bar = self.generate_bar(context, bar_length, rng)
            if bar not in found:
                found.append(bar)
                if len(found) == n:
                    break
        return found
