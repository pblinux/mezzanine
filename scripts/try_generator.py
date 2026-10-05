"""Command-line prototype of the core loop: listen to candidates, pick one, repeat.

Usage: python scripts/try_generator.py [--order 2] [--candidates 3] [--bpm 100] [--seed N]
"""

import argparse
import random
import time

import pretty_midi

from mezzanine.audio.synth import Synth
from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, load_corpus
from mezzanine.generator.markov import MarkovModel

BAR_LENGTH = 4 * STEPS_PER_BEAT  # one 4/4 bar


def describe(events: list[Event]) -> str:
    return " ".join(
        f"{'rest' if e.pitch is None else pretty_midi.note_number_to_name(e.pitch)}/{e.duration}" for e in events
    )


def play(synth: Synth, events: list[Event], step_seconds: float) -> None:
    for event in events:
        if event.pitch is None:
            time.sleep(event.duration * step_seconds)
        else:
            synth.play_note(event.pitch, event.duration * step_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--order", type=int, default=2)
    parser.add_argument("--candidates", type=int, default=3)
    parser.add_argument("--bpm", type=float, default=100)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()

    # Only 4/4 tunes for now, so every candidate is one 4/4 bar
    melodies = [m for m in load_corpus("train") if m.time_signature == (4, 4)]
    model = MarkovModel(args.order).fit(melodies)
    rng = random.Random(args.seed)
    step_seconds = 60 / args.bpm / STEPS_PER_BEAT
    print(f"Order-{args.order} model trained on {len(melodies)} melodies in 4/4.")

    phrase: list[Event] = []
    with Synth() as synth:
        while True:
            options = model.candidates(phrase, BAR_LENGTH, args.candidates, rng)
            for i, bar in enumerate(options, 1):
                print(f"  [{i}] {describe(bar)}")
                play(synth, bar, step_seconds)
                time.sleep(0.5)
            choice = input("Pick 1-%d, Enter to regenerate, p to play the phrase, q to quit: " % len(options))
            if choice == "q":
                break
            if choice == "p":
                play(synth, phrase, step_seconds)
            elif choice.isdigit() and 1 <= int(choice) <= len(options):
                phrase.extend(options[int(choice) - 1])
                print(f"Phrase so far ({len(phrase)} events), playing it back:")
                play(synth, phrase, step_seconds)

    print(f"Final phrase: {describe(phrase)}")


if __name__ == "__main__":
    main()
