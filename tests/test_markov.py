import random

import pytest

from mezzanine.generator.corpus import Event, Melody
from mezzanine.generator.markov import MarkovModel, phrase_role

BAR = 16


def test_phrase_roles():
    assert [phrase_role(bar, 8) for bar in range(8)] == ["body"] * 3 + ["half"] + ["body"] * 3 + ["end"]
    assert [phrase_role(bar, 4) for bar in range(4)] == ["body", "half", "body", "end"]
    assert phrase_role(8, 8) == "body"  # the next phrase starts again


def test_phrase_aware_model_needs_metric():
    with pytest.raises(ValueError):
        MarkovModel(1, metric=False, phrase_length=8)


def cadence_melody():
    """8-bar phrases of running eighth notes that always close on a whole-note C."""
    running = [Event(p, 2) for p in (64, 62, 64, 67, 69, 67, 64, 62)]
    phrase = running * 7 + [Event(60, BAR)]
    return Melody("cadences", phrase * 4, 0, BAR, (4, 4))


def test_learned_cadence_moves_to_the_requested_phrase_length():
    model = MarkovModel(1, metric=True, phrase_length=8).fit([cadence_melody()])
    rng = random.Random(0)
    history = [Event(64, 2)] * 8 * 3  # three bars into the phrase
    for _ in range(10):
        assert model.generate_bar(history, BAR, rng, phrase_length=4) == [Event(60, BAR)]
        assert model.generate_bar(history, BAR, rng, phrase_length=8) != [Event(60, BAR)]


def test_candidates_fill_the_bar_and_respect_the_scale():
    model = MarkovModel(1, metric=True, phrase_length=8).fit([cadence_melody()])
    bars = model.candidates([], BAR, 3, random.Random(1), scale=frozenset({0, 2, 4, 7, 9}))
    assert all(sum(e.duration for e in bar) == BAR for bar in bars)
    assert all(e.pitch is None or e.pitch % 12 in {0, 2, 4, 7, 9} for bar in bars for e in bar)
