# Demo script

*Español: [es/demo.md](es/demo.md)*

A show-and-tell of about 30 minutes, in person, with the app running on one laptop. The demo is
the presentation: slides, if any, only support the "under the hood" part. Times are a guide.

## Before the day

- [ ] `.venv/bin/python scripts/download_data.py` has been run on the demo laptop (corpora,
      SoundFont, face model), and `data/cache` holds the parsed chorales, so startup works offline.
- [ ] `cd web && pnpm build` with the final code.
- [ ] One full rehearsal with a timer, on the same laptop, speakers and room light if possible.
- [ ] EP-40 tested with the laptop by USB-C in Chrome. In its default mode it receives every
      channel and each note plays a fixed pad, whatever the channel or the open group (36–47
      group A, 48–59 B, 60–71 C, 72–83 D; its pads send on channel 1), so:
      "Play the music on" EP-40 with melody and chords on this computer and drums on a channel,
      and the drum map learned (hit the kick, snare and hi-hat pads; at least those three). Any
      pad works as the switch. MIDI thru off. Charged, and its volume and the laptop's balanced.
- [ ] Camera tested with the presenter's face in a room like the presentation room. Calibrate
      the gesture there; a raised-eyebrows or open-mouth gesture is easiest to see from afar.
- [ ] Public demo deployed ([deploy.md](deploy.md)), with a QR code to its URL on a slide or a
      printed card. Open it once shortly before the presentation to wake the server.
- [ ] A screen recording of a full session (AI condition, with sound), as the backup.
- [ ] A finished phrase downloaded as MIDI and WAV, ready to show if the export fails live.

## 30 minutes before

1. Turn off notifications, close other apps, plug in the charger, set the volume to about 70%
   and test the speakers.
2. Start everything with one command: `scripts/start-demo.sh` (add `--lan` for phones on the
   same Wi-Fi; it prints the address for the QR code). It starts the API (about 15 s of
   training; a minute the very first time), builds and starts the interface, and opens
   `http://localhost:3000` in Chrome. Ctrl+C stops it all.
3. If the script can't be used: `.venv/bin/uvicorn mezzanine.api.app:app` in one terminal, and
   `cd web && pnpm build && pnpm preview` in another; open `http://localhost:3000` in Chrome.
4. Wait for "Sounds loaded. Ready to start." Do one quick session to warm up the audio, then
   start a new one.
5. Have these open in other tabs: `http://localhost:8000/docs` (API), the repository on GitHub,
   `experiments/results/final.md`, and a terminal in `pilot/sessions/`.

Settings for the demo: language Spanish, participant `demo`, AI condition, 3 options, style folk,
any scale, 4 bars, chords on, drums off, scan time 1.5 s.

## Script

### 1. The question (2 min)

"What happens when the musical idea is bigger than what the body can do?" People with very
limited movement (spinal cord injury, cerebral palsy, ALS) have adapted instruments, but they map
one gesture to one sound. Text AAC solved the same problem for language with prediction: the
system proposes, the person chooses. Mezzanine does that for music.

Show the space bar: "This is the only input for the next 15 minutes."

### 2. Without AI: direct mapping (2 min)

Start a session in the **direct** condition and build one bar, one note at a time. Let it feel
slow. "This is the baseline: one note per selection. Eight bars take about 128 presses and five
or six minutes."

### 3. With AI: building a phrase (6 min)

New session, **AI** condition. While it scans, explain what the audience sees and hears:

- The highlight moves in a fixed order: the options group, then the controls group. A press
  enters a group, a second press chooses. Each option plays its bar when highlighted, with its
  chords. Point out the ring, the inverted colors, the ▶ marker and the click: never color alone.
- Choose a bar. "The bar I chose becomes the context for the next options."
- Use **New options** once: "the person can always refuse what the AI proposes."
- Use **Undo** once: "every bar in the phrase is a choice, and choices can be taken back."
- Use **Pause**: "nothing moves until I press again."
- Finish the 4 bars: the last bar closes with a cadence. Play the whole phrase.

**Invite an evaluator** to build a phrase with the space bar. This is the strongest moment of the
demo: let them do it without help. Then show the QR code: everyone can try the public demo on
their phone, tapping anywhere on the screen as the switch. Without internet, serve it on the
local network instead (`pnpm preview:lan`, phones on the same Wi-Fi, accept the certificate
warning once) and put that address in the QR code.

### 4. Musical range (3 min)

From the setup, quickly show:

- **Style:** pop or Bach chorales: the same model and settings learned from another corpus; the
  options and the chords change.
- **Scale:** pentatonic: "no two notes clash, a common choice in music therapy."
- **Drums:** on, under the options and the phrase; "they follow the melody and never set the
  pace: the scanning speed stays the person's."
- **On a real instrument:** turn the drums on, with the EP-40 as the drum output, and build two
  bars: the drums of the options and the phrase now play on the device's own kit, following
  the generated groove. "The AI's music can leave the laptop and go to any MIDI instrument."

### 5. Adapting to the person (5 min)

- **Calibration:** run the reaction test (8 presses). The suggestion is 1.5 × the 90th
  percentile of the reactions; the facilitator decides.
- **Camera switch:** turn it on, calibrate a gesture (relaxed face, then the gesture), and make a
  few selections with the face only. "The video never leaves this laptop. The gesture must be
  held, so blinks and twitches don't count."
- **A different switch:** press a pad of the EP-40 instead of the space bar. "Any MIDI note
  works as the switch: a big pad, a keyboard, or the adapted switches with MIDI that already
  exist." Each press is logged with what made it.

### 6. Take the music home (1 min)

At the end of a session, download the phrase as MIDI (melody and chord tracks) or audio.

### 7. Under the hood (8 min)

- **Architecture:** browser (scanning, timing and audio, so network delays never affect
  measurements) + local FastAPI (generation and logs). Show `/docs`.
- **The model:** a Markov chain over (pitch, duration) events, conditioned on the position in the
  bar and the bar's role in the phrase; samples twice as many bars as it offers and keeps the
  most different. Harmony: an HMM learned from the corpus chord annotations. Why not a deep
  model: the proposal chose low risk, and the evaluation shows a small, explainable model is
  enough for this interaction.
- **Rigor:** variants chosen with 5-fold cross-validation; the test split used once per style,
  after freezing the model. Tell the correction openly: "In the preliminary presentation I said
  order 2 was best; that came from looking at the test set. With cross-validation, order 1 won."
- **Results** (`experiments/results/final.md`):
  - Simulated user, 8-bar phrases: **88% fewer presses** (16 vs 128) and **60–85% less time**
    than direct mapping.
  - The trade-off: fidelity to the phrase the person had in mind is 0.48–0.61 with AI vs
    0.86–0.91 direct. More options raise fidelity and cost time; the person chooses.
  - Generated bars match the test melodies in rhythm and harmony (for example 1.6% vs 1.8% weak
    sixteenths and 98% notes in key, folk), and copy only 0.1–0.4% of bar pairs verbatim.
- **Engineering:** tests (51 Python, 8 web), CI on every push, session logs per round in
  `pilot/sessions/` (open one).

### 8. Responsibility and what's next (3 min)

- The AI never composes on its own; no "autocomplete the rest".
- Privacy: pseudonymous IDs, everything local, camera off by default.
- Limitations: no real users yet, so no measure of perceived authorship; Western tonal corpora.
- Next: a pilot with real users with a university accessibility program; public demo in
  January 2027.

Close: "AI doesn't replace the artist. It lets someone become one."

## If something fails

| Problem | What to do |
|---|---|
| "Couldn't reach the Mezzanine API" | The API isn't running or is still training: check the terminal, wait 15 s, reload. |
| No sound | Check the volume and output device; click once on the page (browsers start audio after a user gesture); reload. |
| The camera doesn't detect the gesture | Better light, face closer, recalibrate, or try another gesture. If it still fails, say so and go on with the space bar: the camera is optional by design. |
| The EP-40 isn't detected or doesn't sound | Check the USB-C cable and that Chrome was allowed to use MIDI devices; reconnect it and reload the setup page. If it still fails, set "Play the music on" back to this computer and continue: MIDI is optional by design. |
| The export fails | Show the files downloaded before the day. |
| The laptop fails | Play the screen recording and explain over it. |

## Likely questions

**Technical quality and innovation**

- *Why a Markov chain and not a transformer?* Low risk in the available time, as the approved
  proposal set; it trains in seconds, runs offline on a laptop and is explainable. The evaluation
  shows it is enough: the bottleneck of this interaction is the person's time per choice, not
  the richness of the model.
- *How do you know the music is coherent?* Perplexity on held-out melodies, and generated bars
  compared with real ones: rhythm, notes in key, stable tones on strong beats, stepwise motion,
  cadences at phrase ends. All against baselines.
- *Isn't the test evaluation contaminated?* Model selection used cross-validation only; the test
  split was used once per style, after freezing the model, and the runs are recorded.
- *Does it plagiarize the corpus?* 0.1–0.4% of generated bar pairs appear verbatim in the
  training melodies (10–11% with order 3, one more reason for order 1).

**Management, security, ethics and compliance**

- *Why no pilot with users?* The risk the proposal anticipated happened, and the mitigation it
  set was applied, strengthened with the simulated user. The pilot moves to a partnership with a
  university accessibility program. See `docs/proposal-alignment.md`.
- *What data do you store?* Per round: options, action, times, input. Pseudonymous ID, local
  files, gitignored. Never used for training. See `docs/ethics.md`.
- *Can it be attacked?* It runs on localhost only, validates every input, and stores no secrets.
  Exposing it to a network would need authentication and HTTPS first.
- *Licenses?* Nottingham GPL-3.0, POP909 MIT, Bach in the public domain (music21 edition used by
  permission, not redistributed), SoundFont free to use; nothing redistributed.

**Novelty and impact**

- *What's new?* Prediction as an instrument: single-switch scanning over generated musical
  options, evaluated like AAC. To my knowledge no existing system does this.
- *Who benefits?* People with very limited movement first; also anyone with little musical
  training, and music therapists.
- *Did people with disabilities try it?* Not yet, and the results don't claim it. That is the
  next step.
