# Contributing to Mezzanine

Mezzanine is an open project: anyone is welcome to use it, adapt it, and help make music more
accessible. This page says how to get started and what a contribution needs.

## Ways to help

- **Try it and report what doesn't work**, especially with real switches, adapted controllers,
  screen readers, phones and tablets. Open an issue with what you did, what you expected and
  what happened.
- **Accessibility feedback** from people who use switch access, music therapists and
  facilitators is the most valuable contribution of all.
- **Translations**: every string of the interface is in `web/i18n/locales/<lang>.json`. A new
  language should be reviewed by a native speaker before it is used with participants.
- **New styles**: a corpus with a license that allows it, loaded like `src/generator/pop909.py`
  or `src/generator/chorales.py`, with its own final evaluation (`experiments/run_final.py`).
- **Code**: bugs, tests, documentation.

## Before you start

Read `README.md` (what the project is and why it is built this way) and `CLAUDE.md` (working
conventions). Set up the project as `README.md` describes under "Getting started".

## What a contribution needs

- **The accessible design principles are requirements**, not preferences
  (`docs/accessibility.md`): one switch is enough, the scan order is predictable and the scan
  time adjustable, feedback is never color alone, contrast meets WCAG AA, nothing flashes, and
  the person always keeps creative control. A change to the interface keeps all of them.
- **Tests pass**: `.venv/bin/python -m pytest`, `cd web && pnpm test && pnpm typecheck`, and,
  for interface changes, the accessibility audit (`pnpm audit:a11y`).
- **Interface text** goes in the locale files, never in components.
- **Repository content is in English**; project documents in `docs/` also have a Spanish version
  in `docs/es/`.
- **Commits** follow [Conventional Commits](https://www.conventionalcommits.org/).
- **Data stays out of the repository**: corpora, SoundFonts and models are downloaded by
  `scripts/download_data.py` from their sources, under their own licenses.
- **Session logs may hold participant data**: they stay in `pilot/sessions/`, which is
  gitignored, and never go into an issue or a pull request.

## License

By contributing, you agree that your contribution is licensed under the MIT License of this
project (`LICENSE`).
