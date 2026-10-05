# Mezzanine

> Codename for the "Augmentative Music" (Música Aumentativa) project. Technical brief that gives
> Claude Code its initial context. The formal proposal has already been approved and must not be
> edited — this document is the implementation guide; it lives in the repo and is updated as the
> project moves forward.

**About the name:** a mezzanine is the intermediate floor between two levels. That is what the
system builds: the intermediate layer between the little signal the body can give and the full
music the person has in mind. It is also a nod to Massive Attack's album *Mezzanine*, whose
concert sparked the idea.

## Context

Capstone project for a Master's in Computer Science (graduate program in Artificial
Intelligence). Final delivery in the first week of December; public demo in January as a
recruitment activity for the graduate program. The author travels with reduced availability
during part of the project, so the plan is deliberately broken down into work blocks (see the
project `checklist`) rather than fixed monthly dates.

## What the project is

A generative AI system that translates a **minimal, discrete** input signal into **coherent**
musical phrases, keeping creative control in the person's hands — the AI never composes
autonomously, it only expands what a limited intention can express.

Designed first for people with very limited voluntary movement (spinal cord injury, cerebral
palsy, ALS), who today only have direct gesture-to-sound mapping instruments (such as AUMI)
without any layer that builds coherent phrases. Second, it works as a compositional support tool
for anyone with limited musical training.

In essence, it is the musical equivalent of a text-based Augmentative and Alternative
Communication (AAC) system: instead of predicting and completing words from a minimal signal, it
predicts and completes music.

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

## Scope decisions

The project was deliberately cut down from a more ambitious version so it would be feasible in
the available time. These decisions are intentional — do not reopen them without discussing
first:

**In scope (MVP):**
- Input through a simulated switch (keyboard/click), not a camera.
- Low-risk generative core: an existing symbolic model, or alternatively a Markov chain trained
  on a public MIDI corpus — **no** deep model is trained from scratch, and no personalization
  with a custom corpus in this phase.
- Output through a software synthesizer (no hardware dependency).
- Session logging (selection times, chosen sequences) for evaluation.
- Accessible design principles applied to the scanning interface (see below).

**Out of scope (future work, do not build unless explicitly decided otherwise):**
- Camera input / gesture recognition (MediaPipe).
- Personalizing the model with the user's own corpus.
- Full integration with musical hardware (EP-40, EP-136) — optional only if there is time left
  at the end, never a dependency of the core.
- Collaboration with a disability organization for real-world validation.
- Generative visual layer and critical commentary layer on AI (original live-performance
  vision — a possible future evolution, not part of this delivery).

## Accessible design decisions

Applied to the scanning interface. They are not additional engineering, they are design
constraints to respect when implementing the core:

- Scan time is **adjustable**, never fixed.
- Redundant feedback: visual **and** auditory, never color alone.
- Large selection target, with minimum WCAG AA contrast (4.5:1).
- Predictable scan order, consistent across sessions.
- Option to pause scanning, not just select at the exact instant.
- No flashing or fast animations (photosensitivity risk).
- Document these decisions and their rationale in the final report.

## Data

- Public MIDI corpus for the generative model: **Nottingham Dataset** (folk melodies,
  lightweight, a good starting point) or **Lakh MIDI Dataset** (much larger, useful if the
  simple model falls short). Symbolic data, not raw audio.
- No user-specific corpus is required in this phase.
- The evaluation pilot generates its own session data (times, chosen sequences) — input for
  analysis, not for training.

## Tech stack (starting point, adjustable)

- **Python** for the whole pipeline.
- MIDI: `pretty_midi` or `mido`.
- Audio synthesis: `FluidSynth` (software, no hardware dependency).
- Messaging between components: `python-osc` (leaves the door open to a future visual layer).
- Scanning interface: **open decision** — a simple local web page with a keyboard listener, or
  a native Python interface (pygame/tkinter). Prioritize whatever allows the fastest iteration
  given the available time; do not over-design this part.

## Evaluation plan

- **Main:** controlled pilot with volunteers who simulate the movement restriction (they only
  use the switch), comparing 1-to-1 direct mapping (no AI) against selecting generated
  candidates (with AI).
- **Metrics:** time to build a recognizable musical phrase; perceived authorship (short
  survey); quality/coherence of the generated sequences on a test set held out from the corpus.
- **Contingency:** if the pilot cannot be coordinated in time, evaluate generation quality
  objectively against the test set, without relying on participants.
- **Preliminary experiments:** Markov model order (1 vs. 2 vs. 3); number of candidates per
  round (2 vs. 3 vs. 4); effect of scan speed on the time to build a phrase.

## Suggested repo structure

```
mezzanine/
├── CLAUDE.md                # this file
├── README.md
├── data/
│   └── corpus/               # public MIDI corpus (probably gitignored if large)
├── src/
│   ├── input/                 # simulated switch interface + timed scanning
│   ├── generator/              # generative model (Markov / pretrained model)
│   ├── audio/                  # synthesis and output
│   └── session/                 # session logging
├── experiments/                 # preliminary experiments (Markov order, number of candidates, scan speed)
└── pilot/                        # pilot protocol, simple consent form, data analysis
```

## Where to start

The project's interactive checklist (with saved progress) has the full breakdown by work block,
starting with tasks for today that don't need full-time availability: set up the environment,
download the corpus, a first script that plays a MIDI note. Use it as the source of truth for
progress; this file is the background technical reference.
