"""Drums under the melody: a 4/4 groove shaped by rules that react to the music.

Deterministic on purpose: the same bar at the same place in the phrase always gets the same
drums, so a bar sounds the same when offered, when the phrase is played back and when exported.

- The groove: kick on beats 1 and 3, snare on 2 and 4, closed hi-hat on eighth notes.
- The melody: a busy bar thins the hi-hat to quarter notes to leave it room; a sparse bar
  (long notes) moves the hi-hat to sixteenths to keep the pulse going; a long melody note that
  starts off the main beats gets a kick under it.
- The phrase (roles as in markov.phrase_role): a fill on the last beat of the bar that closes
  the phrase, a crash when the next phrase starts, and a short pickup halfway through.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from mezzanine.generator.corpus import STEPS_PER_BEAT, Event
from mezzanine.generator.markov import phrase_role

# General MIDI percussion keys (channel 10)
KICK, SNARE, CLOSED_HAT, CRASH = 36, 38, 42, 49
LOW_TOM, MID_TOM, HIGH_TOM = 45, 47, 50

BUSY_ONSETS = 7  # this many melody onsets or more in a bar: thin the hi-hat
SPARSE_ONSETS = 2  # this many or fewer: fill in with sixteenths
LONG_NOTE = 2 * STEPS_PER_BEAT  # a half note or longer


@dataclass(frozen=True)
class DrumHit:
    """One drum hit on the sixteenth-note grid."""

    step: int  # grid steps from the start of the bar (or of the phrase, for whole phrases)
    key: int  # General MIDI percussion key
    velocity: int


def _onsets(bar: Sequence[Event]) -> list[tuple[int, Event]]:
    step, onsets = 0, []
    for event in bar:
        if event.pitch is not None:
            onsets.append((step, event))
        step += event.duration
    return onsets


def drum_bar(bar: Sequence[Event], bar_index: int, phrase_length: int, bar_length: int = 4 * STEPS_PER_BEAT) -> list[DrumHit]:
    """Drums for one bar of melody, the bar_index-th (0-based) of the piece."""
    beat = STEPS_PER_BEAT
    onsets = _onsets(bar)
    role = phrase_role(bar_index, phrase_length)
    hits: list[DrumHit] = []

    # Groove: kick on 1 and 3, snare on 2 and 4
    hits += [DrumHit(0, KICK, 100), DrumHit(2 * beat, KICK, 90)]
    hits += [DrumHit(beat, SNARE, 90), DrumHit(3 * beat, SNARE, 95)]

    # Hi-hat density answers the melody's
    if len(onsets) >= BUSY_ONSETS:
        hat_steps = range(0, bar_length, beat)
    elif len(onsets) <= SPARSE_ONSETS:
        hat_steps = range(0, bar_length, 1)
    else:
        hat_steps = range(0, bar_length, beat // 2)
    hits += [DrumHit(s, CLOSED_HAT, 70 if s % beat == 0 else 50) for s in hat_steps]

    # A long melody note off the main beats gets a kick under it
    hits += [
        DrumHit(step, KICK, 80)
        for step, event in onsets
        if event.duration >= LONG_NOTE and step % (2 * beat) != 0 and step % beat == 0
    ]

    # Phrase shape
    if role == "end":
        fill_start = 3 * beat
        hits = [h for h in hits if h.step < fill_start]  # the fill replaces the last beat
        toms = [SNARE, HIGH_TOM, MID_TOM, LOW_TOM]
        hits += [DrumHit(fill_start + i, key, 85 + 5 * i) for i, key in enumerate(toms)]
    elif role == "half":
        hits += [DrumHit(bar_length - 1, SNARE, 70)]
    if bar_index > 0 and bar_index % phrase_length == 0:
        hits = [h for h in hits if not (h.step == 0 and h.key == CLOSED_HAT)]
        hits.append(DrumHit(0, CRASH, 100))

    return sorted(hits, key=lambda h: (h.step, h.key))


def drum_phrase(events: Sequence[Event], phrase_length: int, bar_length: int = 4 * STEPS_PER_BEAT) -> list[DrumHit]:
    """Drums for every complete bar of a phrase, with steps from the start of the phrase."""
    hits, bar, filled, index = [], [], 0, 0
    for event in events:
        bar.append(event)
        filled += event.duration
        if filled >= bar_length:
            hits += [DrumHit(h.step + index * bar_length, h.key, h.velocity) for h in drum_bar(bar, index, phrase_length, bar_length)]
            bar, filled, index = [], 0, index + 1
    return hits
