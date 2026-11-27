# Accessible design decisions

*Español: [es/accessibility.md](es/accessibility.md)*

Mezzanine is meant for people who can give only one reliable movement, such as a press, a blink
held a little longer or a facial gesture. For them, the interface is the instrument. These
principles were fixed before the interface was built and treated as requirements, not as
polish. This document gives each one, why it matters and how the app meets it, with the code
that does it.

The main references are the [Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/WCAG22/)
at level AA, and common practice in switch-access AAC (augmentative and alternative
communication) systems, where timed scanning is the standard way to choose with a single switch.

## 1. One switch is enough

**Why.** Some people can control only one movement, and even that one can be tiring. If any
part of the app needs a second input, such as a pointer, a second key or a long text entry
during the session, they are locked out of it.

**How.** During a session everything is reachable with the same single switch: choosing a bar
and also listening to the phrase, asking for new options, undoing, pausing and finishing. The
switch can be any key, a click or tap anywhere, or optionally a held facial gesture or a note
from a MIDI device, so adapted switches with a MIDI interface or a large pad can be used
(`web/app/composables/useScanner.ts`, `press()`; `useMidi.ts`). The setup screen is filled in by a
facilitator, as with switch-access AAC devices.

## 2. Row-column scanning, with a predictable order

**Why.** Scanning lets one switch choose among many items: the app highlights them one at a
time and the person presses when the right one is lit. Grouping items in rows (group-item
scanning) shortens the wait. The order has to be predictable, because people who use switches
learn to anticipate the highlight and press when it arrives; an order that changes forces them
to watch and react every time, which is slower and more tiring. This is also why interfaces that
rearrange themselves, such as LLM-generated UIs, were rejected for this project.

**How.** The highlight steps through the groups (options, controls); a press enters a group and
the highlight steps through its items; a second press selects. The order of groups and items
never changes, and after every selection scanning starts again from the first group. If the
person doesn't press within two passes over a group's items, scanning returns to the groups, so
entering the wrong group is never a dead end (`useScanner.ts`, `itemLoops`).

The lit item is always on screen. On a phone the whole session fits in one screen (two columns
of pads, the phrase as one row of slots, compact controls), and wherever it doesn't, such as a
phone held sideways, the page scrolls to the lit item each time the highlight moves, instantly,
without a scrolling animation (`pages/session.vue`).

## 3. Scan time is adjustable, never fixed

**Why.** Reaction time varies a lot between people and conditions, and over the course of a
session as fatigue sets in. A fixed speed is too fast for some, who can't select what they
want, and too slow for others, who get bored. WCAG 2.2.1 (Timing Adjustable) asks for the same.

**How.** The time each item stays highlighted is a setting (1.5 s by default). A short reaction
test with the switch suggests a value: 8 trials, presses faster than 150 ms are discarded as
anticipations, and the suggestion is 1.5 × the 90th percentile of the reactions, kept between 1
and 10 s (`web/app/utils/calibration.ts`, `pages/calibrate.vue`). The facilitator decides
whether to use it. Musical options stay lit at least as long as it takes to hear the whole bar.

## 4. Scanning can be paused

**Why.** A person may need to rest, talk or think without the highlight moving on, and should
not have to hit an exact instant to keep their place. WCAG 2.2.2 (Pause, Stop, Hide) applies to
moving content.

**How.** Pause is one of the scannable controls, and the Esc key pauses too, for the facilitator. While paused
nothing moves or sounds; the next press resumes scanning from the first group.

## 5. Redundant feedback: visual and auditory, never color alone

**Why.** People with low vision, color blindness or cortical visual impairment may not see a
color change, and people who can't watch the screen all the time need to hear where the
highlight is. WCAG 1.4.1 (Use of Color) asks that color not be the only cue.

**How.** The highlighted item changes in four ways at once: a thick ink ring, a fill (an option
pad fills with its own color and its text turns white, like a pad lighting up on an instrument;
other items fill with ink), a ▶ marker, and a short click sound. A setting switches to a neutral
highlight, black with yellow text for every item, for people who find it easier to follow one
fixed contrast. Selecting plays a distinct three-note sound. Musical options play their bar when
highlighted, and other items are read aloud by the optional voice, in the interface language. A
screen-reader live region announces what is highlighted (`web/app/assets/main.css`,
`useAudio.ts`, `useSpeech.ts`, `pages/session.vue`).

## 6. Large targets with WCAG AA contrast

**Why.** Large targets help people with limited vision and people who use a pointer with tremor
or poor precision; AA contrast (4.5:1 for text) keeps text readable for people with low vision.

**How.** Options are large pads and controls large buttons; buttons are at least 3 rem high, and
text starts at 18 px. The typeface is Atkinson Hyperlegible Next, designed by the Braille
Institute for readers with low vision (distinct letterforms such as I, l and 1, or 0 and O),
served with the app so it works offline. Measured contrast ratios of the palette (`main.css`):

| Pair | Ratio |
|---|---|
| Ink text `#1b1d3a` on the background `#e7ecf3` | 13.8:1 |
| Ink text on white | 16.4:1 |
| Secondary text `#4a5068` on the background | 6.7:1 |
| White text on a lit pad: blue `#1d4ed8`, orange `#c2410c`, green `#047857`, purple `#7e22ce` | 6.7, 5.2, 5.5 and 7.0:1 |
| Pad colors (labels, notes, edges) on white | 6.7, 5.2, 5.5 and 7.0:1 |
| White text on a lit control (ink) | 16.4:1 |
| Neutral highlight: yellow `#ffd84d` on black | 15.2:1 |
| Highlight ring (ink) against the background | 13.8:1 |
| Error `#a10000` on the background | 7.0:1 |
| Borders `#6b7088` on the background (non-text, 3:1 required) | 4.1:1 |

Each AI option has its own color, and the bars of the phrase keep the color of the option they
were chosen from, so the phrase shows how it was built. Options are always numbered, so the color
is never the only way to tell them apart. The phrase is shown as a tape with a slot per bar of the
chosen length: empty slots are dashed and numbered, so the progress is visible as well as written.

## 7. No flashing or fast animation

**Why.** Flashing content can trigger seizures in people with photosensitive epilepsy (WCAG
2.3.1, Three Flashes), and motion can distract or overwhelm people with attention or vestibular
difficulties.

**How.** Every animation and transition is disabled globally (`main.css`). The highlight moves
in discrete steps, at most twice per second at the shortest allowed scan time (0.5 s), far
below the three flashes per second that WCAG sets as the limit.

## 8. Involuntary presses are ignored

**Why.** Tremor, spasms or a bouncing switch can produce several presses where the person meant
one, which would select an item they didn't want.

**How.** Presses closer than 300 ms to the previous one are ignored, whatever made them
(`ignoreRepeatMs`). On a touch screen a press is a completed tap, which the browser cancels
when the finger scrolls, so scrolling the page never presses; a mouse or pen still presses as
soon as it goes down. A small panel in the session shows every press: what made it (the space bar,
a click, a MIDI note, the camera) and whether it counted or was ignored and why, with a running
count, so a press that didn't count is never a mystery (`web/app/components/InputFeedback.vue`). With a MIDI device, only note-ons press (releasing a pad doesn't), and notes
the device sends back right after receiving them from the app are not taken as presses. With
the camera, a gesture counts only after it is held (400 ms by default,
longer than a natural blink), and the face has to relax before the next press counts
(`web/app/utils/gesture.ts`). The threshold is calibrated per person, halfway between their
relaxed face and their gesture, and so is the level the face must relax below, halfway between
the relaxed face and the threshold, so any face can re-arm the switch. During the session a
small panel shows the camera image (it can be hidden), the gesture's strength against the
threshold, how long it has been held, and whether the switch is ready, waiting for the face to
relax, or has just pressed, all in words as well as graphics. A person and a facilitator can see
why a gesture did or didn't count.

## 9. The person stays in control of the music

**Why.** This is the project's central ethical principle (see [ethics.md](ethics.md)): the AI
widens what a person can express, it doesn't compose for them. A choice that can't be undone or
an option that can't be refused would quietly take that control away.

**How.** Every bar in the phrase was chosen by the person. They can undo the last bar, ask for
new options when none fits, and listen to the whole phrase at any time. Extra sound that could
overwhelm some people (drums) is off by default.

## 10. Language

**Why.** Screen readers and speech synthesis choose pronunciation from the page language, and
participants should hear the interface in their own language.

**How.** The interface is available in Spanish and English; the choice sets the page `lang`
attribute and the voice, and is logged with each session. All strings live in
`web/i18n/locales/`, so a new language can be added and reviewed by a native speaker without
touching components.

## Verification

- **Automated audit:** `web/scripts/audit-a11y.mjs` (`pnpm audit:a11y`) runs axe-core 4.14.1 with
  the WCAG 2.0–2.2 A and AA rules and best practices on eight states of the interface (setup,
  setup with every section open, calibration, camera setup, and a session scanning groups,
  scanning options, paused and finished), in English and Spanish, driving a real session with
  the keyboard switch. Result on 2026-11-27, after the visual redesign: no violations in any of
  the 16 checks. (A first audit on 2026-10-06 covered four states.)
- **Keyboard only:** the whole app can be used without a mouse.
- **Not yet verified with users:** whether these defaults (scan time, hold time, two item passes)
  suit people with motor disabilities needs the pilot with users planned after this project.
  The app logs per-press latency and the input used, so those defaults can be tuned from data.
