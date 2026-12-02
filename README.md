# Mezzanine

**Augmentative Music** (Música Aumentativa): a generative AI system that turns a minimal, discrete
input signal into coherent musical phrases, while keeping creative control in the person's hands.

Capstone project for a Master's in Computer Science (graduate program in Artificial
Intelligence).

> **About the name:** a mezzanine is the intermediate floor between two levels. That is what the
> system builds: the intermediate layer between the little signal the body can give and the full
> music the person has in mind. It is also a nod to Massive Attack's album *Mezzanine*, whose
> concert sparked the idea.

## Motivation

People with very limited voluntary movement (spinal cord injury, cerebral palsy, ALS) today only
have direct gesture-to-sound mapping instruments, such as AUMI, without any layer that builds
coherent phrases. Mezzanine is the musical equivalent of a text-based Augmentative and
Alternative Communication (AAC) system: instead of predicting and completing words from a
minimal signal, it predicts and completes music.

The AI never composes autonomously; it only expands what a limited intention can express.
Secondarily, the system works as a compositional support tool for anyone with limited musical
training.

## Architecture — the core loop

```
Minimal input   →  Timed        →  Generative model     →  User        →  Audio
(switch/key)       scanning        (2-4 coherent            selection      output
                                    musical candidates)                    (synthesis)
                                           ↑_______________________________|
                                      (accumulated context / feedback)
```

1. The person gives a minimal signal (key/click simulating a physical switch).
2. The interface presents options through timed scanning (row-column style).
3. The generative model produces 2 to 4 candidate musical continuations, coherent with the
   context interpreted so far.
4. The person selects an option with the same minimal signal.
5. The chosen option is played and becomes part of the context for the next round.

## Scope

**In scope (MVP):**
- Input through a simulated switch (keyboard/click), or optionally a facial gesture read by the
  camera or a note from a MIDI device (see below).
- Low-risk generative core: an existing symbolic model, or a Markov chain trained on a public
  MIDI corpus. No deep model is trained from scratch, and no personalization with a custom
  corpus in this phase.
- Output through a software synthesizer (no hardware dependency), or optionally a MIDI device.
- Session logging (selection times, chosen sequences) for evaluation.
- Three styles: folk (Nottingham), pop (POP909) and classical (Bach chorales), each with its own
  generator and harmonizer. The generator uses the same settings in every style, the ones that
  gave the best generated music on each corpus; the harmonizer's weights were chosen per style.
- Optional scale constraint (major or pentatonic) applied to both conditions; the pentatonic
  scale has no clashing notes, a common choice in music therapy.
- Phrase-aware generation: the model knows each bar's role in the phrase (last bar, end of the
  first half, or other), learned from the corpus' 8-bar phrases, so options close the phrase
  with a cadence on the length chosen in the setup (4 or 8 bars).
- Diverse options: the generator samples twice as many bars as it offers and keeps the most
  different ones, so a round never wastes the person's time on near-identical options.
- Camera switch (optional, off by default): a held facial gesture (open the mouth, raise the
  eyebrows, smile or close both eyes) works as the switch, read in the browser with MediaPipe's
  face landmarker; the video never leaves the computer. The gesture must be held (400 ms by
  default, longer than a natural blink) and the face must relax before the next press, so
  twitches and blinks don't count. A short calibration sets the threshold halfway between the
  relaxed face and the gesture, per participant. During the session a small panel shows the
  camera image (optional), the gesture's strength against the threshold and whether it is ready,
  held or detected. Keyboard and clicks keep working, and each press is logged with what made it.
- MIDI device (optional, off by default), through Web MIDI in Chrome or Edge: any note from a
  device, such as a pad on a Teenage Engineering EP-40 or an adapted switch with a MIDI
  interface, works as the switch, and the music can play on a device, each part (melody,
  chords, drums) on its own channel or kept on the computer (by default the drums go to channel
  1 and melody and chords stay on the computer, since a drum sampler can't play them in tune).
  Drums can play the device's own kit: a drum map sends each sound (kick, snare, hi-hat…) to
  the note of the pad chosen for it, learned by hitting the pad, and says which group and pad of
  a Teenage Engineering EP sampler that note plays (36–47 group A, 48–59 B, 60–71 C, 72–83 D,
  whatever the channel or the group open on the device). Scanning cues always play on the computer, every note still sounding is released when playback stops, and a device echoing back
  the notes it was sent (MIDI thru) is not taken as a press. Presses are logged with their source.
- Drums (optional, off by default), also drawn under each option and each bar of the phrase on a
  step grid (hi-hat and crash, snare and toms, kick, each with its own shape): a 4/4 groove shaped by rules that react to the music,
  thinner when the melody is busy, a fill where the phrase closes and a crash where the next
  one starts. They play under each option and the phrase, never as a free-running loop, so the
  scanning speed stays the person's own.
- Take the music home: at the end of a session the phrase can be downloaded as MIDI (melody and
  chord tracks) or as audio rendered with the same SoundFont.
- Instruments: each style has its own sounds from the General MIDI SoundFont (folk: violin and
  nylon guitar; pop: electric piano and a warm pad; classical: church organ and choir), and the
  facilitator can choose the melody and chord instruments among 19 and listen to them before
  the session. Downloads use the same instruments.
- Harmonic accompaniment (optional): chords under the melody, one per half-bar, from a hidden
  Markov model learned from the Nottingham chord annotations. Chords are chosen left to right, so
  bars already chosen keep the chords they were heard with.
- Accessible design principles applied to the scanning interface.

**Future work:**
- Personalizing the model with the user's own corpus.
- Deeper integration with musical hardware beyond MIDI notes (clock sync, loading the phrase as
  samples or patterns on devices such as the EP-40 or EP-133).
- Real-world validation with a disability organization.
- Generative visual layer and a critical commentary layer on AI, towards a live performance.

## Accessible design principles

Design constraints for the scanning interface:

- Scan time is **adjustable**, never fixed. A short reaction test with the switch suggests a
  starting value (1.5 × the 90th percentile of the participant's reactions, at least 1 s); the
  facilitator decides whether to use it.
- Redundant feedback: visual **and** auditory, never color alone.
- Large selection target, with minimum WCAG AA contrast (4.5:1).
- Predictable scan order, consistent across sessions.
- Scanning can be paused, so selection doesn't depend on hitting the exact instant.
- No flashing or fast animations (photosensitivity risk).

## Data

- **[Nottingham Dataset](https://github.com/jukedeck/nottingham-dataset)** — about 1,000 folk
  melodies in MIDI, with chord annotations: the folk style.
- **[POP909](https://github.com/music-x-lab/POP909-Dataset)** (MIT) — 909 pop songs with a
  separate melody track and beat, chord and key annotations (Wang et al., ISMIR 2020): the pop
  style. Melodies are quantized with the annotated beats, kept where the meter is 4/4, split at
  instrumental breaks, and transposed to C major or A minor; all segments of a song share its
  train/validation/test split.
- **Bach chorales** — the four-part chorales of the [music21](https://www.music21.org) corpus
  (Bach's music is in the public domain; the MusicXML edition by Margaret Greentree is
  distributed with music21 by her permission, so it is read from the installed corpus and not
  redistributed here): the classical style. The melody is the soprano and the chords come from
  all four voices. Bach harmonized many tunes more than once, so chorales with the same soprano
  contour share a split.
- **[GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS)** — General MIDI SoundFont
  used for synthesis.
- Sessions log their own data (times, chosen sequences), used for
  analysis, not for training.

## Evaluation

The evaluation needs no participants; testing with real users is future work.

- **Interaction efficiency (simulated user):** like the keystroke-savings evaluations of text
  AAC systems, a simulated person builds real 8-bar phrases from held-out melodies with one
  switch, following the app's scanning rules, with the AI (listening to the candidates and
  picking the closest to the bar they have in mind) and with 1-to-1 direct mapping (one note
  at a time). Measured: switch presses, time, and fidelity to the intended phrase; also the
  number of candidates per round (2 vs. 3 vs. 4) and the scanning speed
  (`experiments/simulated_user.py`).
- **Model selection:** variants are compared with 5-fold cross-validation over the train and
  validation melodies; the test melodies are used once, at the end, to report the chosen model.
- **Smoothing and sampling:** Witten-Bell vs. interpolated Kneser-Ney (perplexity), and
  generating from the counts of the longest context seen vs. from smoothed probabilities, with
  a check of how much generated music is copied verbatim from the training melodies
  (`experiments/sampling.py`). Kneser-Ney predicts the small chorale corpus better, but no
  change made better generated music, so every style keeps Witten-Bell and backoff sampling.
- **Musical coherence of generated bars**, compared with held-out melodies: perplexity,
  rhythm (onsets on weak sixteenths), share of notes in key, stable tones on strong beats,
  stepwise motion vs. leaps, and pitch-class distribution overlap
  (`experiments/markov_order.py`, `bar_rhythm.py`, `harmonic_coherence.py`), cadences at
  phrase ends (`phrase_cadence.py`), and how different the options in a round are
  (`candidate_diversity.py`).
- **Harmonization** against the chords annotated in the corpus: accuracy, consonance of
  on-beat melody notes and rate of chord changes, compared with simple rules
  (`experiments/harmonization.py`).
- **Not measured here:** perceived authorship and real-world usability need people. A pilot
  with users (comparing both conditions, with an authorship survey) is planned after this
  project, together with a university accessibility program that has offered support. The
  app already logs everything such a pilot needs (`pilot/sessions/`).

## Technology

- **Generator and session logging:** Python, served locally through a REST API (FastAPI).
- **Scanning interface:** a web app built with Nuxt, running in the browser, available in
  Spanish and English (`@nuxtjs/i18n`). The language is chosen in the setup, sets the page
  language for screen readers and the voice, and is logged with each session.
- **Audio:** synthesized in the browser from the same General MIDI SoundFont, so sound stays
  in sync with the visual scanning feedback. FluidSynth (Python) is kept for experiments and
  the command-line prototype.

Why a web interface:

- **Auditable accessibility.** Web tooling (axe, Lighthouse, screen readers, keyboard
  navigation) makes it possible to verify the WCAG requirements and report the results, not
  just state that they were followed.
- **Precise timing.** Scanning, audio and response times are measured in the browser with
  `performance.now()`, so network latency never affects the metrics.
- **Easy to demo.** It runs fully offline on one machine and opens in any browser, including a
  tablet the audience can try.

A REST API is enough because the interaction is turn-based: the server never needs to push
data to the client. A native cross-platform app (e.g. Compose Multiplatform) was ruled out: it
would duplicate the generator and the audio stack per platform, and multi-device support is not
part of the scope.

## Getting started

Requirements: Python 3.11+, [FluidSynth](https://www.fluidsynth.org/), Node.js and pnpm.

```bash
# macOS
brew install fluid-synth

python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'

# Download the corpora and the SoundFont into data/
.venv/bin/python scripts/download_data.py

# Audio check: play middle C for one second
.venv/bin/python scripts/play_note.py 60 1

# Corpus statistics
.venv/bin/python experiments/explore_corpus.py

# Local API for the scanning interface (docs at http://localhost:8000/docs). It trains the
# models at startup: about 15 s, and about a minute the very first time (it parses the chorales)
.venv/bin/uvicorn mezzanine.api.app:app --reload

# Tests
.venv/bin/python -m pytest

# Scanning interface, with the API running (http://localhost:3000)
cd web && pnpm install && pnpm dev

# For a demo: the API and a production build of the interface with one command (Ctrl+C stops
# both; --lan also serves phones on the same Wi-Fi)
scripts/start-demo.sh

# The same by hand: a production build of the interface (faster and steadier than the dev server)
cd web && pnpm build && pnpm preview

# The same build for phones and tablets on the local network, over HTTPS (the browser only
# allows audio, the camera and MIDI on secure pages); accept the certificate warning once
cd web && pnpm build && pnpm preview:lan

# Public demo (Firebase Hosting + Cloud Run), after the one-time setup in docs/deploy.md
scripts/deploy.sh <firebase-project-id>

# Accessibility audit (axe-core) of every interface state, with the API and the preview running
cd web && CHROME_PATH=/path/to/chrome pnpm audit:a11y
```

## Documentation

Each document is in English, with a Spanish version under `docs/es/`.

- [Alignment with the approved proposal](docs/proposal-alignment.md): what was delivered for each
  objective, experiment and metric, and why anything changed.
- [Accessible design decisions](docs/accessibility.md): each principle of the scanning
  interface, why it matters and how the app meets it.
- [Ethics, privacy, security and compliance](docs/ethics.md): creative control, originality,
  bias, session data, the camera, local-only security and data licenses.
- [Related work and what is new](docs/related-work.md): accessible instruments, AAC, music
  generation, and the project's impact.
- [Public demo deployment](docs/deploy.md): Firebase Hosting and Cloud Run, in a public mode
  that records nothing.
- [Demo script](docs/demo.md): a 30-minute show-and-tell, the setup checklist, fallbacks and
  likely questions.

## Contributing and license

Mezzanine is meant to grow as a community project: see [CONTRIBUTING.md](CONTRIBUTING.md).

The code is released under the [MIT License](LICENSE). The data it downloads keeps its own
licenses (Nottingham GPL-3.0, POP909 MIT, the music21 edition of the Bach chorales by
permission, GeneralUser GS free to use, MediaPipe's face model Apache 2.0); see
[docs/ethics.md](docs/ethics.md#compliance-licenses-and-data).

## Repository structure

```
mezzanine/
├── data/                # downloaded corpus and SoundFont (gitignored)
├── docs/                # project documents (English; Spanish in docs/es/)
├── src/                 # Python package, imported as `mezzanine`
│   ├── input/           # simulated switch + timed scanning
│   ├── generator/       # generative model (Markov chain)
│   ├── audio/           # synthesis and output
│   ├── session/         # session logging
│   └── api/             # REST API for the scanning interface
├── web/                 # scanning interface (Nuxt, client-only)
├── tests/               # automated tests
├── scripts/             # setup and utility scripts
├── experiments/         # preliminary experiments and corpus exploration
└── pilot/               # session logs (gitignored), for the future user pilot
```
