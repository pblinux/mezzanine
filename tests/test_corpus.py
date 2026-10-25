from collections import Counter

from mezzanine.generator.corpus import in_split, split_of

NAMES = [f"tune{i}" for i in range(5000)]


def test_split_is_stable_and_roughly_70_15_15():
    splits = Counter(split_of(name) for name in NAMES)
    assert [split_of(name) for name in NAMES[:50]] == [split_of(name) for name in NAMES[:50]]
    assert abs(splits["test"] / len(NAMES) - 0.15) < 0.02
    assert abs(splits["validation"] / len(NAMES) - 0.15) < 0.02


def test_development_is_train_plus_validation_and_never_test():
    for name in NAMES:
        assert in_split(name, "development") == (in_split(name, "train") or in_split(name, "validation"))
        assert not (in_split(name, "development") and in_split(name, "test"))


def test_harmonizations_of_one_chorale_tune_share_its_split():
    assert {split_of(f"chorale-abc123#bwv{i}") for i in range(10)} == {split_of("chorale-abc123")}
