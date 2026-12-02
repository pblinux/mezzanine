# Mezzanine — guidance for Claude Code

Read `README.md` first: it describes the project, architecture, scope, accessibility
principles, data and evaluation plan. This file only holds working instructions.

## Project context

- Master's capstone project. Final delivery in the first week of December 2026; public demo in
  January 2027 as a recruitment activity for the graduate program.
- The formal proposal is already approved and must not be edited. `README.md` and this file
  are the implementation guide and are updated as the project moves forward.
- The author travels with reduced availability during part of the project, so work is split
  into blocks tracked in an interactive checklist outside the repo. That checklist is the source
  of truth for progress; don't duplicate it in the repo. When a task is finished, say which
  checklist item it closes.

## Scope rules

- The scope in `README.md` was cut down on purpose to be feasible in the available time. Do not
  reopen it without discussing first.
- Do not build anything listed under "Future work" (custom corpus, deeper hardware
  integration, visual layer) unless explicitly decided otherwise. MIDI devices (input as a switch,
  output of the music) are in scope since 2026-11-27, always optional and off by default. Hardware
  is never a dependency of the core.
- No deep model trained from scratch: the generative core is a Markov chain on the public corpus
  or an existing symbolic model.
- The accessible design principles are hard requirements for the scanning interface, not
  nice-to-haves. Their rationale must be documented for the final report.
- The scanning interface is a Nuxt web app (client-side only, `ssr: false`) talking to a local
  FastAPI REST API; see "Technology" in `README.md` for the rationale. The interface and its
  accessibility are a highlight of the graduation defense, so they deserve care, but keep the
  rest of the stack simple.
- Timing-critical work (scan timer, audio, response times) runs in the browser; the backend
  only generates candidates and stores session logs.
- The interface calls the API at `/api` on its own origin: the Nuxt server proxies it to the
  local FastAPI (`nuxt.config.ts`), and the public demo uses a Firebase Hosting rewrite. The API
  listens on localhost only.

## Conventions

- All repo content — docs, code comments, docstrings, program output — is in English. The one
  exception is the interface's translations: every user-facing string of the web app lives in
  `web/i18n/locales/<lang>.json` (English and Spanish today), never hard-coded in components.
  New languages should be reviewed by a native speaker before being used with participants.
- Project documents live in `docs/<name>.md` (English) with a Spanish translation in
  `docs/es/<name>.md`; keep both in sync when either changes.
- Commits follow Conventional Commits and never include Claude attribution or co-author lines.
- Code lives in `src/<module>` and is imported as `mezzanine.<module>` (see `pyproject.toml`).
- Downloaded data lives in `data/` and is gitignored; `scripts/download_data.py` recreates it.
- Pilot session data may contain participant data: keep it under `pilot/sessions/`, which is
  gitignored.

## Commands

```bash
.venv/bin/pip install -e '.[dev]'            # install the package, dependencies and test tools
.venv/bin/python scripts/download_data.py    # fetch corpora (Nottingham, POP909) + SoundFont + face model
.venv/bin/python scripts/play_note.py        # audio smoke test
.venv/bin/python experiments/explore_corpus.py
.venv/bin/python experiments/<name>.py [--style folk|pop] [--final]   # --final only once, at the end
.venv/bin/uvicorn mezzanine.api.app:app --reload   # local API, docs at /docs
.venv/bin/python -m pytest                   # tests (they don't need the downloaded corpus)
cd web && pnpm dev                           # scanning interface on :3000 (needs the API)
scripts/start-demo.sh [--lan] [--no-build]   # API + interface for a demo, one command; Ctrl+C stops all
cd web && pnpm build && pnpm preview         # production build, for demos
cd web && pnpm build && pnpm preview:lan     # same build over HTTPS for phones on the local network
cd web && pnpm test                          # frontend unit tests (Vitest)
cd web && pnpm typecheck
scripts/deploy.sh <firebase-project-id>   # public demo, see docs/deploy.md (records no sessions)
cd web && CHROME_PATH=... pnpm audit:a11y  # axe audit of every UI state (API + preview running)
```

The API trains a model and a harmonizer per style at startup (about 15 s). The Bach chorales come from the music21 package; they are parsed once and cached in `data/cache`, so the very first start takes about a minute.

`web/` pins TypeScript 6: `vue-tsc` doesn't support TypeScript 7 yet.

FluidSynth comes from Homebrew (`brew install fluid-synth`); `src/__init__.py` sets
`HOMEBREW_PREFIX` so `pyfluidsynth` (and `pretty_midi`'s rendering) can find the library.
