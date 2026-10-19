"""Command-line prototype of the core loop: listen to candidates, pick one, repeat.

Usage: python scripts/try_generator.py [--order 1] [--candidates 3] [--bpm 100] [--seed N] [--participant ID] [--no-metric] [--scale any|major|pentatonic]

Each run is logged to pilot/sessions/.
"""

import argparse
import random
import time

import pretty_midi

from mezzanine.audio.synth import Synth
from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, load_corpus
from mezzanine.generator.markov import MarkovModel
from mezzanine.generator.scales import SCALES
from mezzanine.session.log import SessionLogger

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
    parser.add_argument("--order", type=int, default=1)
    parser.add_argument("--candidates", type=int, default=3)
    parser.add_argument("--bpm", type=float, default=100)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--participant", default="dev")
    parser.add_argument("--no-metric", action="store_true", help="ignore the position within the bar")
    parser.add_argument("--scale", choices=list(SCALES), default="any")
    args = parser.parse_args()

    # Only 4/4 tunes for now, so every candidate is one 4/4 bar
    melodies = [m for m in load_corpus("development") if m.time_signature == (4, 4)]
    model = MarkovModel(args.order, metric=not args.no_metric).fit(melodies)
    rng = random.Random(args.seed)
    step_seconds = 60 / args.bpm / STEPS_PER_BEAT
    kind = "plain" if args.no_metric else "metric"
    print(f"Order-{args.order} {kind} model trained on {len(melodies)} melodies in 4/4.")

    config = {"order": args.order, "candidates": args.candidates, "bpm": args.bpm, "seed": args.seed, "metric": not args.no_metric, "scale": args.scale}
    log = SessionLogger(args.participant, "ai", config)

    phrase: list[Event] = []
    round_index = 0
    options: list[list[Event]] = []
    with Synth() as synth:
        while True:
            if not options:
                options = model.candidates(phrase, BAR_LENGTH, args.candidates, rng, SCALES[args.scale])
            for i, bar in enumerate(options, 1):
                print(f"  [{i}] {describe(bar)}")
                play(synth, bar, step_seconds)
                time.sleep(0.5)
            shown_at = log.elapsed()
            choice = input("Pick 1-%d, Enter to regenerate, p to play the phrase, q to quit: " % len(options))
            response_time = round(log.elapsed() - shown_at, 3)

            selected = int(choice) - 1 if choice.isdigit() and 1 <= int(choice) <= len(options) else None
            action = "quit" if choice == "q" else "replay" if choice == "p" else "select" if selected is not None else "regenerate"
            log.round(round_index, options, action, selected, response_time)
            round_index += 1

            if action == "quit":
                break
            if action == "replay":
                # Keep the same candidates; they are played again after the phrase
                play(synth, phrase, step_seconds)
                time.sleep(0.5)
                continue
            if action == "select":
                phrase.extend(options[selected])
                print(f"Phrase so far ({len(phrase)} events), playing it back:")
                play(synth, phrase, step_seconds)
            options = []

    log.end(phrase)
    print(f"Final phrase: {describe(phrase)}")
    print(f"Session logged to {log.path}")


if __name__ == "__main__":
    main()
