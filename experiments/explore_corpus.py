"""Initial exploration of the Nottingham corpus (melodies only).

Prints basic statistics useful for designing the Markov model:
size, pitch range, durations, tempos and keys.
"""

from collections import Counter
from pathlib import Path

import pretty_midi

MELODY_DIR = Path(__file__).resolve().parents[1] / "data" / "corpus" / "nottingham" / "melody"

files = sorted(MELODY_DIR.glob("*.mid"))
pitches: Counter[int] = Counter()
durations: Counter[float] = Counter()
tempos: Counter[int] = Counter()
keys: Counter[str] = Counter()
notes_per_tune: list[int] = []
failed = 0

for path in files:
    try:
        midi = pretty_midi.PrettyMIDI(str(path))
    except Exception:
        failed += 1
        continue
    bpm = midi.get_tempo_changes()[1][0]  # every tune has an initial tempo
    beat = 60 / bpm
    tempos[round(bpm)] += 1
    for key in midi.key_signature_changes[:1]:
        keys[pretty_midi.key_number_to_key_name(key.key_number)] += 1
    notes = [n for inst in midi.instruments for n in inst.notes]
    notes_per_tune.append(len(notes))
    for note in notes:
        pitches[note.pitch] += 1
        # Duration in beats, rounded to sixteenth notes
        durations[round((note.end - note.start) / beat * 4) / 4] += 1

total = sum(pitches.values())
print(f"Melodies: {len(files)} ({failed} could not be read)")
print(f"Total notes: {total}  |  per melody: min {min(notes_per_tune)}, "
      f"mean {total / len(notes_per_tune):.0f}, max {max(notes_per_tune)}")
print(f"Pitch range: {pretty_midi.note_number_to_name(min(pitches))} – "
      f"{pretty_midi.note_number_to_name(max(pitches))} ({len(pitches)} distinct pitches)")
print("Most common pitches:", ", ".join(f"{pretty_midi.note_number_to_name(p)} {c / total:.1%}"
                                         for p, c in pitches.most_common(8)))
print("Most common durations (beats):", ", ".join(f"{d} {c / total:.1%}" for d, c in durations.most_common(8)))
print("Tempos (BPM):", ", ".join(f"{t}: {c}" for t, c in tempos.most_common(5)))
print("Keys:", ", ".join(f"{k}: {c}" for k, c in keys.most_common(8)) if keys else "no key signatures")
