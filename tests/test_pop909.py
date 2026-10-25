from mezzanine.generator.corpus import split_of
from mezzanine.generator.pop909 import chord_label, pitch_class, transposition


def test_pitch_class_names():
    assert [pitch_class(n) for n in ("C", "C#", "Db", "Gb", "B", "Cb")] == [0, 1, 1, 6, 11, 11]


def test_major_goes_to_c_and_minor_to_a():
    assert transposition("G:maj") == 5  # G up a fourth is C (smallest shift)
    assert transposition("Gb:maj") == 6
    assert transposition("E:min") == 5  # E minor up a fourth is A minor
    assert transposition("A:min") == 0


def test_chord_labels_fold_into_the_harmonizer_vocabulary():
    assert chord_label("G:maj", 0) == "G"
    assert chord_label("A:min7/b7", 0) == "Am"  # inversion dropped, seventh folded
    assert chord_label("D:sus4(b7)", 0) == "D"  # suspended chords approximated by the major triad
    assert chord_label("B:maj", 1) == "C"  # transposed with the song
    assert chord_label("N", 0) is None
    assert chord_label("C:aug", 0) is None


def test_segments_of_a_song_share_its_split():
    assert {split_of(f"pop909-001#{i}") for i in range(10)} == {split_of("pop909-001")}
