"""Pick candidates that differ from each other, so every choice the person makes counts.

Options that sound almost the same waste a scanning round: the person has to listen to all of
them for what is really one choice.
"""

from collections.abc import Sequence

from mezzanine.generator.corpus import Event


def _steps(bar: Sequence[Event], pitch_classes: bool = False) -> tuple[list[int | None], list[bool]]:
    """The pitch sounding at each grid step (None for rests), and whether a note starts there."""
    pitches: list[int | None] = []
    onsets: list[bool] = []
    for event in bar:
        pitch = event.pitch % 12 if pitch_classes and event.pitch is not None else event.pitch
        pitches += [pitch] * event.duration
        onsets += [event.pitch is not None] + [False] * (event.duration - 1)
    return pitches, onsets


def bar_distance(a: Sequence[Event], b: Sequence[Event], pitch_classes: bool = False) -> float:
    """0 for identical bars, 1 for bars that share no melody and no rhythm.

    Half melody (share of steps where a different pitch sounds) and half rhythm (share of
    steps where one bar starts a note and the other doesn't). Both bars must have the same length.
    With pitch_classes, the same note in another octave counts as the same pitch.
    """
    pitches_a, onsets_a = _steps(a, pitch_classes)
    pitches_b, onsets_b = _steps(b, pitch_classes)
    if len(pitches_a) != len(pitches_b):
        raise ValueError("Bars must have the same length")
    steps = len(pitches_a)
    melody = sum(x != y for x, y in zip(pitches_a, pitches_b)) / steps
    rhythm = sum(x != y for x, y in zip(onsets_a, onsets_b)) / steps
    return (melody + rhythm) / 2


def select_diverse(bars: Sequence[list[Event]], n: int) -> list[list[Event]]:
    """Greedily pick n bars, each as far as possible from the ones already picked.

    Starts from the first bar, so with sampled bars the first pick is an ordinary sample;
    each next pick maximizes its distance to the closest bar already chosen.
    """
    chosen = list(bars[:1])
    remaining = list(bars[1:])
    while remaining and len(chosen) < n:
        best = max(remaining, key=lambda bar: min(bar_distance(bar, c) for c in chosen))
        chosen.append(best)
        remaining.remove(best)
    return chosen
