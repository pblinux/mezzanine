# Alignment with the approved proposal

*Español: [es/proposal-alignment.md](es/proposal-alignment.md)*

The project proposal ("Música Aumentativa", approved before development started) is not edited.
This document maps each of its commitments to what was delivered, and explains every change
with the reason and the date it was decided.

## Objectives

| Proposal | Status | Where |
|---|---|---|
| **General:** a generative AI system that turns a minimal, discrete input signal into coherent musical phrases, while the person keeps full creative control | Met | The whole app. The AI only proposes: the person chooses every bar, can undo, ask for new options or listen again, and nothing is added to the phrase without the person's selection. |
| Simulated switch input with timed row-column scanning | Met | `web/app/composables/useScanner.ts`: group-item scanning (rows are the option and control groups, columns their items), with one switch: key, click, or optionally a held facial gesture. |
| A generative model trained on a public MIDI corpus that proposes candidate continuations coherent with the context already played | Met, extended | `src/generator/`: a metric-aware Markov chain (order 1, position in the bar, role of the bar in the phrase) trained on Nottingham, plus pop (POP909) and classical (Bach chorales) styles. |
| The complete loop input → generation → selection → audio output | Met | Nuxt interface + local FastAPI; audio is synthesized in the browser with a General MIDI SoundFont. The chosen bar becomes the context of the next round. |
| Evaluate the system with a controlled pilot comparing interaction with and without generative assistance | Replaced, as the proposal's own mitigation foresaw | See [The pilot](#the-pilot). Both conditions exist in the app (AI and 1-to-1 direct mapping) and are compared with a simulated user. |

## Experiments

| Proposal | Status | Where |
|---|---|---|
| Compare Markov orders 1, 2 and 3 by the perceived coherence of the continuations | Met objectively; perception needs people | `experiments/markov_order.py` (orders 0–4, 5-fold cross-validation, test perplexity once), `bar_rhythm.py`, `harmonic_coherence.py`, `phrase_cadence.py`. |
| Compare 2, 3 and 4 candidates per round and their effect on speed and quality | Met (simulated) | `experiments/simulated_user.py`: more options raise fidelity to the intended phrase and cost time (2 options: 80% time saved, fidelity 0.55; 4 options: 60%, 0.60, folk). |
| Measure the effect of scanning speed on the time to build a phrase | Met (simulated) | `experiments/simulated_user.py`, scanning speeds from 1.0 to 4.0 s per item. |

## Success metrics

| Proposal | Status |
|---|---|
| Time to build a recognizable musical phrase (seconds) | Measured with the simulated user: 8 bars in about 1.6 min with AI and 3 options. |
| Comparison with and without generative assistance (seconds) | Measured with the simulated user: 60–85% less time and 88% fewer switch presses than direct mapping, across the three styles and scanning speeds. |
| Perceived authorship, reported by the person in a survey | **Not measured.** It needs real participants; it is the main limitation, left for the planned pilot with users. |
| Quality and coherence of generated sequences, on a test set separate from the corpus | Met. Variants were selected with validation and cross-validation only; the test split was used once per style, after freezing the model (`experiments/results/final.md`, `final-chorale.md`). |

## Changes and their justification

### The pilot

The proposal's risk table lists "difficulty coordinating the pilot with volunteers", with this
mitigation: *run the pilot in September, before traveling; if that's not possible, evaluate the
generation quality objectively against a test set.*

That risk happened: there was no time to recruit and run sessions with participants during the
travel period. The mitigation was applied, and strengthened:

- **2026-10-19:** the objective evaluation on a held-out test set was planned as the main
  evidence, with a simulated-user evaluation of interaction efficiency added on top (the
  keystroke-savings method used to evaluate text AAC systems), so that the "with vs. without AI"
  comparison is still answered quantitatively.
- **2026-10-25:** the pilot was formally left out of this project. A university innovation
  division with an accessibility program offered to support a pilot with real users after the
  project. The app already logs everything that pilot needs (each round, response times,
  switch latency, input source, condition, language) under `pilot/sessions/`.

What this does not cover, stated as a limitation: perceived authorship and real-world usability
can only be measured with people, and a simulated user does not replace participants with
disabilities.

### Data: POP909 instead of the Lakh MIDI Dataset

The proposal lists Lakh MIDI and Nottingham. Lakh was replaced by
[POP909](https://github.com/music-x-lab/POP909-Dataset) (MIT license) for the pop style because
Lakh files don't say which track is the melody (it has to be guessed per file) and carry no
chord or beat annotations, while POP909 has a separate melody track and annotated beats, chords
and key. Those annotations are what the metric-aware model and the harmonizer need. The Bach
chorales of the music21 corpus were added as a third style; they are read as MusicXML from the
installed package, not MIDI, since that is how music21 distributes them.

### Camera input

The proposal lists camera input as explicitly out of scope, as a guard against over-scope.
It was added on **2026-10-25**, only after the core loop, the evaluation and the final test-split
run were finished and the model was frozen, so it took no time from any committed objective.
It is optional and off by default: a held facial gesture works as the same single switch (read
in the browser with MediaPipe; the video never leaves the computer), and keyboard and click keep
working. It widens who can use the app, which is the project's purpose, without changing the
scanning design.

### MIDI devices (musical hardware)

The proposal lists the integration of musical hardware as out of scope. On **2026-11-27**, with
everything committed already delivered and documented, the author decided to add generic MIDI
support through Web MIDI, in two directions: any note from a device (a pad of a Teenage
Engineering EP-40, a keyboard, or an adapted switch with a MIDI interface) works as the single
switch, and the music can play on a device, each part on its own channel. It is optional and off
by default, and the app works the same without a device, so hardware never becomes a dependency
of the core. The switch side widens the kinds of switches people can use, which serves the
project's purpose; the output side connects the generated music to a real instrument. Deeper
integration (clock sync, sending the phrase as samples or patterns) stays as future work.

### Additions that support the objectives

Not promised in the proposal, built after the core worked: an optional scale constraint (major or
pentatonic), phrase-aware cadences, diverse candidates, harmonic accompaniment (an HMM learned
from the corpus chord annotations), optional rule-based drums, scan-speed calibration from the
person's reaction times, Spanish and English interface, and downloading the phrase as MIDI or
audio. None of them adds a dependency to the core loop.

### Correction to the preliminary presentation

The preliminary presentation reported "order 2 with bar position" as the best model (test
perplexity 13.86). That choice had been made by looking at the test split. The selection was
redone with 5-fold cross-validation on the development data, which chose order 1 with bar
position (and phrase role), and the test split was then kept for a single final run. The app
uses order 1 since **2026-10-19** (commit `b6bfa43`).

## Schedule

| Proposal | What happened |
|---|---|
| September: pipeline phase 1 (input, generator, scanning) | Started 2026-10-05. Corpus, Markov model, CLI prototype, session logging. |
| October: pipeline phase 2 and the pilot | 2026-10-06: REST API and the scanning interface. 2026-10-19: model selection with cross-validation, phrases, diversity, harmony, i18n, export. 2026-10-25: simulated-user evaluation, drums, pop and classical styles, final test-split run, camera switch. Pilot replaced (see above). |
| November: preliminary analysis, adjustments for the demo | Documentation, report and demo preparation. |
| First week of December: final delivery and demo | As planned. |

Development started later than planned and was concentrated in a few full-time blocks, as the
proposal's "limited time" risk anticipated.
