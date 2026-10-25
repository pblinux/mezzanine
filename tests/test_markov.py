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


def test_rare_contexts_still_give_enough_candidates():
    # Only one continuation was ever seen at the cadence, but the person still needs options
    model = MarkovModel(1, metric=True, phrase_length=8).fit([cadence_melody()])
    history = [Event(64, 2)] * 8 * 3
    bars = model.candidates(history, BAR, 3, random.Random(0), phrase_length=4)
    assert len(bars) == 3
    assert [Event(60, BAR)] in bars  # the learned cadence is still offered


def test_pool_keeps_the_most_different_candidates():
    from mezzanine.generator.diversity import bar_distance, select_diverse

    a = [Event(60, 16)]
    near_a = [Event(60, 8), Event(60, 8)]
    far = [Event(72, 4), Event(None, 4), Event(67, 4), Event(64, 4)]
    assert bar_distance(a, a) == 0
    assert bar_distance(a, near_a) < bar_distance(a, far)
    assert select_diverse([a, near_a, far], 2) == [a, far]


def test_harmony_voicing_puts_the_root_in_the_bass():
    from mezzanine.generator.harmony import chord_name, voicing

    assert chord_name(frozenset({7, 11, 2, 5})) == "G"  # G7 folds into G
    assert chord_name(frozenset({2, 5, 9})) == "Dm"
    pitches = voicing("G")
    assert pitches[0] % 12 == 7 and pitches[0] < min(pitches[1:])
    assert sorted(p % 12 for p in pitches[1:]) == [2, 7, 11]


def test_bar_distance_can_ignore_octaves():
    from mezzanine.generator.diversity import bar_distance

    low, high = [Event(60, 8), Event(64, 8)], [Event(72, 8), Event(76, 8)]
    assert bar_distance(low, high) == 0.5  # every step has a different pitch, same rhythm
    assert bar_distance(low, high, pitch_classes=True) == 0


@pytest.mark.parametrize("smoothing", ["witten-bell", "kneser-ney"])
def test_smoothed_probabilities_sum_to_one(smoothing):
    model = MarkovModel(1, metric=True, phrase_length=8, smoothing=smoothing).fit([cadence_melody()])
    vocabulary = list(model.counts[0][()])
    for history, position in [([], (BAR, 0)), ([Event(64, 2)], (BAR, 2)), ([Event(30, 3)], (BAR, 7 * BAR))]:
        total = sum(model.probability(e, history, position) for e in vocabulary)
        total += model.probability(Event(1, 1), history, position)  # the one unseen event
        assert total == pytest.approx(1)


def test_smoothed_sampling_still_fills_the_bar():
    model = MarkovModel(1, metric=True, smoothing="kneser-ney", sampling="smoothed").fit([cadence_melody()])
    bar = model.generate_bar([], BAR, random.Random(0))
    assert sum(e.duration for e in bar) == BAR
