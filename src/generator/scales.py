"""Scales that can restrict generation, as pitch classes relative to C.

The corpus is transposed so every melody's tonic is C, so a scale is just a fixed set of
pitch classes. Rests are always allowed.
"""

from mezzanine.generator.corpus import Event

SCALES: dict[str, frozenset[int] | None] = {
    "any": None,  # whatever the corpus taught the model, accidentals included
    "major": frozenset({0, 2, 4, 5, 7, 9, 11}),
    # Major pentatonic: no semitones, so no two notes clash
    "pentatonic": frozenset({0, 2, 4, 7, 9}),
}


def in_scale(event: Event, scale: frozenset[int] | None) -> bool:
    """Whether an event may be played in a scale: rests always, notes if their pitch class is in it."""
    return scale is None or event.pitch is None or event.pitch % 12 in scale
