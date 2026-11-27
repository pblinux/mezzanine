from mezzanine.generator.corpus import Event
from mezzanine.generator.drums import CLOSED_HAT, CRASH, KICK, SNARE, drum_bar, drum_phrase

BAR = 16
FOUR_QUARTERS = [Event(p, 4) for p in (60, 62, 64, 65)]  # 4 onsets: an ordinary bar


def keys_at(hits, key):
    return [h.step for h in hits if h.key == key]


def test_groove_kick_snare_and_eighth_hats():
    hits = drum_bar(FOUR_QUARTERS, 0, 8)
    assert keys_at(hits, KICK)[:2] == [0, 8]
    assert keys_at(hits, SNARE) == [4, 12]
    assert keys_at(hits, CLOSED_HAT) == list(range(0, 16, 2))


def test_hats_answer_the_melody_density():
    busy = [Event(60, 2)] * 8
    sparse = [Event(60, 16)]
    assert keys_at(drum_bar(busy, 0, 8), CLOSED_HAT) == [0, 4, 8, 12]
    assert keys_at(drum_bar(sparse, 0, 8), CLOSED_HAT) == list(range(16))


def test_long_offbeat_note_gets_a_kick():
    bar = [Event(60, 4), Event(64, 8), Event(67, 4)]  # the long E starts on beat 2
    assert 4 in keys_at(drum_bar(bar, 0, 8), KICK)


def test_phrase_end_has_a_fill_and_the_next_phrase_a_crash():
    end = drum_bar(FOUR_QUARTERS, 7, 8)
    assert [h.step for h in end if h.step >= 12] == [12, 13, 14, 15]  # the fill owns the last beat
    assert CRASH in [h.key for h in drum_bar(FOUR_QUARTERS, 8, 8) if h.step == 0]
    assert CRASH not in [h.key for h in drum_bar(FOUR_QUARTERS, 0, 8)]  # not on the very first bar


def test_same_bar_same_drums_and_phrase_offsets():
    assert drum_bar(FOUR_QUARTERS, 3, 4) == drum_bar(FOUR_QUARTERS, 3, 4)
    phrase = drum_phrase(FOUR_QUARTERS * 2 + [Event(60, 8)], 4)  # 2 complete bars and half a bar
    assert max(h.step for h in phrase) < 2 * BAR
    assert [h for h in phrase if h.step >= BAR][0].step == BAR


def test_web_drum_sounds_match_the_generator():
    """The interface maps these keys to a device's pads, so both lists must agree."""
    import re
    from pathlib import Path

    from mezzanine.generator import drums

    source = (Path(__file__).resolve().parents[1] / "web" / "app" / "utils" / "midi.ts").read_text()
    block = re.search(r"DRUM_SOUNDS = \{(.*?)\}", source, re.S).group(1)
    web_keys = {int(key) for key in re.findall(r":\s*(\d+)", block)}
    generator_keys = {drums.KICK, drums.SNARE, drums.CLOSED_HAT, drums.CRASH, drums.LOW_TOM, drums.MID_TOM, drums.HIGH_TOM}
    assert web_keys == generator_keys
