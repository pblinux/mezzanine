"""Simulated-user evaluation: how long does it take to build a phrase, with and without the AI?

Text AAC systems with word prediction are evaluated by simulating a user who types a known text
and counting the keystrokes saved. This does the same for music. A simulated person wants to
build a real 8-bar phrase from unseen melodies, using one switch and the app's scanning rules:

- AI condition: each round the person listens to every candidate once (a whole bar each), then
  picks the one closest to the bar they have in mind. In the "picky" variants, if no candidate is
  close enough they ask for new options (up to 3 times per bar) before settling for the closest.
- Direct condition: the person knows the exact note they want and picks it among the 8 notes of
  the scale and the rest, one eighth note per selection, as the app's direct mapping allows.

Two references show how much the person's choices steer the phrase towards their intention:
always taking the first candidate (no choice), and a random real bar from the same melodies.
The AI condition is also run with 2, 3 and 4 candidates per round, and both conditions with
several scanning speeds (an AI candidate can't go faster than its bar takes to sound).

Timing follows useScanner.ts: groups (options, controls) then items, scanning restarts from the
options after each selection, an AI candidate stays highlighted until its bar has sounded, and
a press comes REACTION seconds after the wanted item lights up.

Measured per phrase: switch presses, time, and fidelity (1 - bar distance to the target bar,
octave-insensitive, averaged over bars; 1 = the phrase the person had in mind).

Usage: python experiments/simulated_user.py [phrases] [--final]
"""

import random
import statistics
import sys

from bar_rhythm import BAR_LENGTH
from phrase_cadence import real_phrases

from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, experiment_splits
from mezzanine.generator.diversity import bar_distance
from mezzanine.generator.markov import MarkovModel

# App defaults (useSettings.ts, api/app.py)
SCAN = 1.5  # seconds per highlighted group or item
BPM = 100
POOL_FACTOR = 2
PHRASE = 8
REACTION = 0.6  # seconds from highlight to press
MAX_REGENERATIONS = 3

BAR_SECONDS = BAR_LENGTH * 60 / BPM / STEPS_PER_BEAT
AI_ITEM = max(SCAN, BAR_SECONDS + 0.4)  # an AI option stays lit until its bar has sounded
SCAN_SPEEDS = [1.0, 1.5, 2.5, 4.0]


def set_scan(seconds: float) -> None:
    global SCAN, AI_ITEM
    SCAN, AI_ITEM = seconds, max(seconds, BAR_SECONDS + 0.4)
DIRECT_OPTIONS = [60, 62, 64, 65, 67, 69, 71, 72, None]  # C major scale and a rest
EIGHTH = STEPS_PER_BEAT // 2

# Time and presses of each move, from the scanning rules
def ai_select(k: int, n: int) -> tuple[float, int]:
    """Enter the options, listen to the whole pass of n candidates, pick the k-th on the second pass."""
    return REACTION + n * AI_ITEM + k * AI_ITEM + REACTION, 2


def ai_regenerate(n: int) -> tuple[float, int]:
    """Enter the options, listen to both passes; back at the groups, controls → "New options" (2nd)."""
    return REACTION + 2 * n * AI_ITEM + SCAN + REACTION + SCAN + REACTION, 3


def direct_select(index: int) -> tuple[float, int]:
    return REACTION + index * SCAN + REACTION, 2


def fidelity(built: list[Event], target: list[Event]) -> float:
    return 1 - bar_distance(built, target, pitch_classes=True)


def nearest_direct_option(pitch: int | None) -> int:
    """Index of the direct option closest to a pitch: same pitch class, or the nearest scale note."""
    if pitch is None:
        return len(DIRECT_OPTIONS) - 1
    scale = DIRECT_OPTIONS[:-2]  # C4..B4: one octave, pitch classes are what count here
    return min(range(len(scale)), key=lambda i: min((scale[i] - pitch) % 12, (pitch - scale[i]) % 12))


def simulate_direct(target_bar: list[Event]) -> tuple[float, int, list[Event]]:
    """Build a bar one eighth note at a time: the note sounding at each eighth of the target."""
    time, presses, built = 0.0, 0, []
    for start in range(0, BAR_LENGTH, EIGHTH):
        step, sounding = 0, None
        for event in target_bar:
            if step <= start < step + event.duration:
                sounding = event.pitch
            step += event.duration
        index = nearest_direct_option(sounding)
        t, p = direct_select(index)
        time, presses = time + t, presses + p
        built.append(Event(DIRECT_OPTIONS[index], EIGHTH))
    return time, presses, built


def simulate_ai(
    model, history, target_bar, rng, n: int, threshold: float | None, choose: bool = True
) -> tuple[float, int, list[Event]]:
    time, presses = 0.0, 0
    for attempt in range(MAX_REGENERATIONS + 1):
        options = model.candidates(history, BAR_LENGTH, n, rng, phrase_length=PHRASE, pool=POOL_FACTOR * n)
        if not choose:
            t, p = ai_select(0, n)
            return t, p, options[0]
        best = min(range(len(options)), key=lambda i: bar_distance(options[i], target_bar, pitch_classes=True))
        good_enough = threshold is None or bar_distance(options[best], target_bar, pitch_classes=True) <= threshold
        if good_enough or attempt == MAX_REGENERATIONS:
            t, p = ai_select(best, n)
            return time + t, presses + p, options[best]
        t, p = ai_regenerate(n)
        time, presses = time + t, presses + p
    raise AssertionError("unreachable")


def main() -> None:
    final = "--final" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--final"]
    count = int(args[0]) if args else 200
    fit, evaluate = ([m for m in ms if m.time_signature == (4, 4)] for ms in experiment_splits(final))
    model = MarkovModel(1, metric=True, phrase_length=PHRASE).fit(fit)
    targets = real_phrases(evaluate)
    targets = random.Random(7).sample(targets, min(count, len(targets)))

    # (label, kind, candidates per round, threshold to accept without asking for new options)
    conditions = [
        ("direct", "direct", 0, None),
        ("AI, 2 options", "ai", 2, None),
        ("AI, 3 options", "ai", 3, None),
        ("AI, 4 options", "ai", 4, None),
        ("AI, 3, picky (≤ 0.40)", "ai", 3, 0.40),
        ("AI, 3, no choice", "first", 3, None),
        ("random real bar", "random", 0, None),
    ]
    all_bars = [bar for phrase in targets for bar in phrase]
    results: dict[str, list[tuple[float, int, float]]] = {name: [] for name, *_ in conditions}
    rng = random.Random(0)
    for target in targets:
        for name, kind, n, threshold in conditions:
            time = presses = 0
            built_bars = []
            history: list[Event] = []
            for target_bar in target:
                if kind == "direct":
                    t, p, bar = simulate_direct(target_bar)
                elif kind == "random":
                    t, p, bar = 0.0, 0, rng.choice(all_bars)
                else:
                    t, p, bar = simulate_ai(model, history, target_bar, rng, n, threshold, choose=kind == "ai")
                    history += bar
                time, presses = time + t, presses + p
                built_bars.append(fidelity(bar, target_bar))
            results[name].append((time, presses, statistics.mean(built_bars)))

    split = "test" if final else "validation"
    print(f"{len(targets)} target phrases of {PHRASE} bars from {split} melodies")
    print(f"Scanning {SCAN} s per item ({AI_ITEM:.1f} s per AI candidate at {BPM} bpm), reaction {REACTION} s")
    direct_time = statistics.mean(t for t, _, _ in results["direct"])
    direct_presses = statistics.mean(p for _, p, _ in results["direct"])
    print(f"{'condition':>24}  {'presses':>8}  {'minutes':>8}  {'time saved':>10}  {'presses saved':>13}  {'fidelity':>8}")
    for name, rows in results.items():
        times, presses, fidelities = zip(*rows)
        t, p = statistics.mean(times), statistics.mean(presses)
        saved = "" if name in ("direct", "random real bar") else f"{1 - t / direct_time:>10.0%}"
        saved_presses = "" if name in ("direct", "random real bar") else f"{1 - p / direct_presses:>13.0%}"
        print(
            f"{name:>24}  {p:>8.1f}  {t / 60:>8.1f}  {saved:>10}  {saved_presses:>13}"
            f"  {statistics.mean(fidelities):>5.2f} ± {statistics.stdev(fidelities):.2f}"
        )


    # Scanning speed: the same choices, timed at other speeds
    print(f"\nScanning speed (AI with 3 options vs direct, {len(targets)} phrases)")
    print(f"{'s per item':>10}  {'direct min':>10}  {'AI min':>8}  {'time saved':>10}")
    for speed in SCAN_SPEEDS:
        set_scan(speed)
        rng = random.Random(0)
        direct = statistics.mean(sum(simulate_direct(bar)[0] for bar in target) for target in targets)
        ai = []
        for target in targets:
            history: list[Event] = []
            total = 0.0
            for target_bar in target:
                t, _, bar = simulate_ai(model, history, target_bar, rng, 3, None)
                history += bar
                total += t
            ai.append(total)
        print(f"{speed:>10.1f}  {direct / 60:>10.1f}  {statistics.mean(ai) / 60:>8.1f}  {1 - statistics.mean(ai) / direct:>10.0%}")


if __name__ == "__main__":
    main()
