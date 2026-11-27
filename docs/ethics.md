# Ethics, privacy, security and compliance

*Español: [es/ethics.md](es/ethics.md)*

Mezzanine is meant for people with disabilities, uses AI to make music, and records how people
use it. Each of those raises questions. This document states the position the project takes on
each one and what in the code supports it.

## Ethics

### The AI widens expression; it never composes on its own

The project's founding principle: the person keeps creative control. In practice:

- Nothing enters the phrase without the person's selection. The AI only proposes 2 to 4 options
  per bar; the person can refuse them all (new options), undo, or listen again.
- There is no "autocomplete the rest" mode, and no part of the phrase is generated without a
  choice. A one-switch user can always say "no" with the same effort as "yes".
- Options are deliberately diverse (the generator samples twice as many bars and offers the most
  different ones), so a round is a real choice rather than variations of a single suggestion.
- The direct-mapping condition (one note per selection, no AI) is in the app, so the person
  can always make music without the model.

Whether people *feel* that the music is theirs can't be measured without them. The planned
pilot with users includes an authorship survey for that reason; until then it is a stated
limitation, not a claim.

### Not presenting the system as more than it is

- The evaluation uses a simulated user, and the results say so. No claim is made about real
  usability or benefit for people with disabilities until a pilot with them exists.
- The simulated user shows the cost of the AI as well as its benefit: phrases built with it are
  less faithful to the phrase the person had in mind (fidelity 0.48–0.61) than note-by-note
  direct mapping (0.86–0.91), in exchange for 88% fewer switch presses. The trade-off is
  reported, not hidden.
- An earlier model choice made by looking at the test split was corrected and disclosed
  ([proposal-alignment.md](proposal-alignment.md#correction-to-the-preliminary-presentation)).

### Originality and the training music

A generative model can reproduce its training data instead of generating. The share of pairs of
consecutive generated bars found verbatim in the training melodies is measured
(`experiments/sampling.py`, 1,000 generated bars per style, development split):

| Style | Copied bar pairs, app model (order 1) | Order 2 | Order 3 (Kneser-Ney) |
|---|---|---|---|
| Folk | 0.4% | 4.1% | 10.1% |
| Pop | 0.1% | 0.8% | 2.7% |
| Classical | 0.4% | 6.7% | 11.2% |

Higher orders copy more, which is one of the reasons for keeping order 1. The model works on
short contexts, so the phrases it helps build are new combinations, not reproductions of songs.

### Cultural bias of the corpora

The three styles (British and American folk tunes, Chinese pop songs, and Bach chorales) all use
Western tonal music on a 12-tone scale in 4/4. Options will sound "right" mostly to people used
to that music, and the system can't propose music from other traditions, meters or tunings. The
optional pentatonic scale widens this a little. A custom corpus chosen with each person is
listed as future work.

### Accessibility as an ethical requirement

The accessible design principles are requirements, not features: an "accessible music tool"
that people with motor disabilities can't operate would be an empty promise. Their rationale and
verification are in [accessibility.md](accessibility.md).

## Privacy

### Session logs

Each session is logged as a JSON Lines file in `pilot/sessions/`: the options shown in each
round, what the person did, response times, switch latency, which input made each press, the
settings, the condition and the language (`src/session/log.py`).

- **No names.** The participant field is a pseudonymous ID; the interface asks the facilitator
  not to use names, and the API only accepts letters, numbers, `-` and `_` (up to 32 characters).
- **Local only.** Logs are written on the computer that runs the API and are never sent
  elsewhere. `pilot/sessions/` is gitignored, so they can't be committed by accident.
- **Purpose limitation.** Session logs are for analysis, never for training the model, as the
  approved proposal states.
- **Before a pilot with people:** informed consent (and, where needed, consent from a legal
  guardian), retention and deletion rules, and the partner institution's ethics review are
  required. They are not part of this project because it has no participants.

### Camera

The camera switch is off by default. When on, video frames are analyzed in the browser with
MediaPipe's face landmarker, whose WebAssembly runtime is bundled with the app and whose model
is served by the local API; no frame, image or landmark is sent anywhere or stored. Only the
fact that a press came from the camera is logged. The browser asks the person for permission
to use the camera, and shows when it is in use.

### MIDI devices

MIDI support is off by default. When used, the browser asks permission to use MIDI devices
(without system-exclusive messages, so the app can't read or change a device's memory). Only
notes are exchanged, with devices connected to the computer; only the fact that a press came
from a MIDI device is logged.

### Other data leaving the computer

Run locally, the app makes no requests outside the local machine. The public demo talks only
to its own site. One exception depends on the browser: the
optional voice uses the browser's speech synthesis, and some browsers offer online voices that
send the text to their provider. That text is only interface labels (such as "Option 2" or
"Undo"), never personal data.

## Security

The app is designed to run on one machine, offline, for a demo or a facilitated session.

- **Local by default.** The API listens on `localhost` (uvicorn's default). The interface reaches
  it through its own server, which forwards `/api` to it, so even when a phone on the local
  network opens the interface (`pnpm preview:lan`, over HTTPS), the API itself is never exposed
  to the network. It has
  no authentication because it is not meant to be exposed to a network as a private service.
- **The public demo** ([deploy.md](deploy.md)) is the one exception, and it is built for it: it
  runs behind Firebase Hosting over HTTPS, records no sessions (so there is nothing to protect
  behind a login), limits the requests of each client, and runs on at most 2 server instances,
  which bounds the cost of any abuse. Authentication would only be needed to record sessions
  on a server, for example in a remote pilot.
- **Validated input.** Every request is validated by Pydantic models: pitches in 0–127, positive
  durations, known styles, scales and conditions, candidate counts in 2–4, and a strict pattern
  for the participant ID, which is part of a file name, so it can't be used to write outside the
  log folder.
- **No overwriting.** Log files are created in exclusive mode; an existing session file is never
  overwritten.
- **No secrets.** The app needs no API keys, accounts or secrets, so there are none to leak and
  no `.env` file is needed. Its only settings are two optional environment variables for the
  public demo (`MEZZANINE_PUBLIC_DEMO`, `MEZZANINE_PATH_PREFIX`), set in the `Dockerfile`.
- **Dependencies.** Python dependencies are declared in `pyproject.toml` and web dependencies are
  locked in `web/pnpm-lock.yaml`. CI installs them from scratch and runs the tests on every push
  (`.github/workflows/ci.yml`).

## Compliance: licenses and data

| Resource | License or terms | How it is used |
|---|---|---|
| [Nottingham Dataset](https://github.com/jukedeck/nottingham-dataset) (MIDI version of the Nottingham Music Database) | GPL-3.0 | Downloaded by `scripts/download_data.py`, not redistributed |
| [POP909](https://github.com/music-x-lab/POP909-Dataset) | MIT | Downloaded by the script, not redistributed; cited (Wang et al., ISMIR 2020) |
| Bach chorales, [music21](https://www.music21.org) corpus | Music in the public domain; the MusicXML edition by Margaret Greentree is distributed with music21 by her permission | Read from the installed package, not redistributed |
| [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) SoundFont | GeneralUser GS License v2.0: free use for music creation, private or commercial, and in software projects | Downloaded by the script; served unmodified by the public demo, which its license allows for software projects |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) face landmarker | Apache 2.0 | Model downloaded by the script and served by the API (or by the public demo) |

No data file is committed to the repository; `scripts/download_data.py` fetches each one from
its original source. The project's own code is written for this project; third-party code is
used only as declared dependencies.
