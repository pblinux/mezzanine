<script setup lang="ts">
// The core loop: scan the options and controls with one switch, build the phrase, log every action
import type { RoundAction } from '~/composables/useApi'
import type { ScanGroup, ScanItem } from '~/composables/useScanner'
import { stepSeconds, totalSteps, type Chord, type DrumHit, type NoteEvent } from '~/utils/music'
import { GestureTrigger, releaseLevel } from '~/utils/gesture'
import { instrumentsFor } from '~/utils/instruments'
import type { GestureState } from '~/components/GestureMonitor.vue'
import { Stopwatch } from '~/utils/stopwatch'

const { t } = useI18n()
const { noteLabel, describe } = useMusicText()
useHead({ title: () => t('session.pageTitle') })

const api = useApi()
const audio = useAudio()
const serverConfig = useServerConfig()
const { settings } = useSettings()

const config = serverConfig.value
const isAi = settings.value.condition === 'ai'
const secondsPerStep = config ? stepSeconds(settings.value.bpm, config.steps_per_beat) : 0
const instruments = instrumentsFor(settings.value.style, { melody: settings.value.melodyInstrument, chords: settings.value.chordInstrument })

const sessionId = ref('')
/** Every choice made: a bar in the AI condition, a single note in the direct one. */
const choices = ref<NoteEvent[][]>([])
/** Which option (0-based) each choice came from, to color the phrase by it. */
const choiceIndices = ref<number[]>([])
/** The drums each chosen bar was offered with, to show the phrase's groove. */
const choiceDrums = ref<DrumHit[][]>([])
const showDrums = isAi && settings.value.drums
const options = ref<NoteEvent[][]>([])
/** Accompaniment of each AI option, one chord per half-bar. */
const optionChords = ref<Chord[][]>([])
/** Drums of each AI option, steps from the start of its bar. */
const optionDrums = ref<DrumHit[][]>([])
const halfBar = config ? config.bar_length / 2 : 8
const finished = ref(false)
const logErrors = ref(0)
const startError = ref('')
const phrase = computed(() => choices.value.flat())

const clock = new Stopwatch()
let roundIndex = 0

function optionLabel(option: NoteEvent[], index: number) {
  return isAi ? t('session.option', { n: index + 1 }) : noteLabel(option[0]!.pitch)
}

// Labels are message keys under "session", translated when shown or spoken
const CONTROLS: { id: string, aiOnly?: boolean }[] = [
  { id: 'listen' },
  { id: 'regenerate', aiOnly: true },
  { id: 'undo' },
  { id: 'pause' },
  { id: 'finish' },
]
const controls = CONTROLS.filter(c => isAi || !c.aiOnly)

const groups = computed<ScanGroup[]>(() => [
  {
    id: 'options',
    label: isAi ? t('session.options') : t('session.notes'),
    items: options.value.map((option, i): ScanItem => ({
      id: `option-${i}`,
      label: optionLabel(option, i),
      onHighlight: () => {
        audio.play(option, secondsPerStep, {
          chords: settings.value.accompaniment ? optionChords.value[i] : [],
          stepsPerChord: halfBar,
          drums: settings.value.drums ? optionDrums.value[i] : [],
        })
      },
      // Keep an AI option highlighted until its whole bar has sounded
      minMs: isAi ? totalSteps(option) * secondsPerStep * 1000 + 400 : 0,
    })),
  },
  { id: 'controls', label: t('session.controls'), items: controls.map(c => ({ id: c.id, label: t(`session.${c.id}`) })) },
])

const scanner = useScanner({ groups, settings, onSelect })

/** Log an action for the current options. Logging never blocks the person playing. */
function log(action: RoundAction, selected: number | null = null, pressLatency: number | null = null) {
  const round = {
    index: roundIndex++,
    options: options.value,
    action,
    selected,
    response_time: clock.seconds(),
    press_latency: pressLatency,
    input: pressLatency === null ? null : scanner.lastInput.value,
  }
  clock.reset()
  api.logRound(sessionId.value, round).catch(() => { logErrors.value++ })
}

// Generating takes milliseconds locally, so the notice only appears when a request is slow (a
// remote server, a cold start): showing it every time would make the screen flicker
const LOADING_NOTICE_MS = 300
const loadingOptions = ref(false)

async function loadOptions() {
  if (isAi) {
    const { candidates: count, style, scale, phraseLength } = settings.value
    const notice = setTimeout(() => { loadingOptions.value = true }, LOADING_NOTICE_MS)
    try {
      const response = await api.candidates(phrase.value, { count, style, scale, phraseLength })
      options.value = response.candidates
      optionChords.value = response.chords
      optionDrums.value = response.drums
    }
    finally {
      clearTimeout(notice)
      loadingOptions.value = false
    }
  }
  else {
    options.value = config!.direct_options[settings.value.scale].map(note => [note])
  }
}

const downloadStatus = ref('')

async function download(format: 'midi' | 'wav') {
  downloadStatus.value = t('session.preparing')
  try {
    const { bpm, style, accompaniment, drums, phraseLength } = settings.value
    const file = await api.exportPhrase(phrase.value, { bpm, style, accompaniment, drums, phraseLength, instruments }, format)
    const link = document.createElement('a')
    link.href = URL.createObjectURL(file)
    link.download = `mezzanine-phrase.${format === 'midi' ? 'mid' : 'wav'}`
    link.click()
    URL.revokeObjectURL(link.href)
    downloadStatus.value = t('session.downloaded')
  }
  catch {
    downloadStatus.value = t('session.downloadError')
  }
}

/** Play the whole phrase, over its chords and drums when they are on. */
async function playPhrase() {
  const { accompaniment, drums, phraseLength } = settings.value
  // Without the API the phrase still plays, just without accompaniment
  const [chords, hits] = await Promise.all([
    accompaniment ? api.harmonize(phrase.value, settings.value.style).catch(() => [] as Chord[]) : [],
    drums ? api.drums(phrase.value, phraseLength).catch(() => [] as DrumHit[]) : [],
  ])
  await audio.play(phrase.value, secondsPerStep, { chords, stepsPerChord: halfBar, drums: hits })
}

async function onSelect(group: ScanGroup, item: ScanItem, pressLatency: number) {
  if (group.id === 'options') {
    const index = group.items.indexOf(item)
    log('select', index, pressLatency)
    choices.value.push(options.value[index]!)
    choiceIndices.value.push(index)
    choiceDrums.value.push(optionDrums.value[index] ?? [])
    if (isAi) await loadOptions()
    return
  }
  switch (item.id) {
    case 'listen':
      log('replay', null, pressLatency)
      await playPhrase()
      break
    case 'regenerate':
      log('regenerate', null, pressLatency)
      await loadOptions()
      break
    case 'undo':
      log('undo', null, pressLatency)
      choiceIndices.value.pop()
      choiceDrums.value.pop()
      if (choices.value.pop() && isAi) await loadOptions()
      break
    case 'pause':
      log('pause', null, pressLatency)
      clock.pause()
      scanner.pause()
      break
    case 'finish':
      await finish(pressLatency)
      break
  }
}

async function finish(pressLatency: number) {
  log('quit', null, pressLatency)
  scanner.stop()
  finished.value = true
  try {
    await api.endSession(sessionId.value, phrase.value)
  }
  catch {
    logErrors.value++
  }
}

// Paused time doesn't count towards response times
watch(scanner.paused, (paused) => { if (!paused) clock.resume() })

// The lit item must always be on screen, also on a phone or a short window: bring it into view
// when the highlight moves, instantly (no scrolling animation)
watch(scanner.highlightedId, async () => {
  await nextTick()
  document.querySelector('.scan-target.highlighted')?.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' })
})

function onKey(event: KeyboardEvent) {
  if (finished.value) return
  if (event.key === ' ' || event.key === 'Enter') {
    event.preventDefault()
    if (!event.repeat) scanner.press('switch', event.key === ' ' ? 'space' : 'enter')
  }
  else if (event.key === 'Escape' && !scanner.paused.value) {
    // Facilitator shortcut, so a session can always be paused from the keyboard
    log('pause')
    clock.pause()
    scanner.pause()
  }
}

// A mouse or pen presses as soon as it goes down. A finger presses on a completed tap instead:
// the browser cancels the tap when the finger scrolls, so scrolling the page never presses.
let lastPointer = ''

function onPointer(event: PointerEvent) {
  lastPointer = event.pointerType
  if (finished.value || event.button !== 0 || event.pointerType === 'touch') return
  event.preventDefault()
  scanner.press('switch', 'click')
}

function onTap() {
  if (finished.value || lastPointer !== 'touch') return
  scanner.press('switch', 'click')
}

onMounted(async () => {
  if (!config || !audio.ready.value) {
    await navigateTo('/') // the setup page loads the config and the sounds
    return
  }
  const { participant, condition, ...rest } = settings.value
  try {
    sessionId.value = await api.startSession(participant, condition, rest)
    await loadOptions()
  }
  catch {
    startError.value = t('session.startError')
    return
  }
  audio.setInstruments(instruments)
  window.addEventListener('keydown', onKey)
  if (cameraActive) startCamera()
  startMidi()
  clock.reset()
  scanner.start()
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  stopCamera()
  stopMidi()
})

// MIDI device (optional): its notes press like the switch, and it can play the music
const midi = useMidi()
const midiOutputId = settings.value.midiOutputId
const midiActive = settings.value.midiInput || !!midiOutputId
let stopMidiListening = () => {}

/** The device that plays the music, if it is connected; otherwise everything plays here. */
const midiOutputName = computed(() => (midiOutputId ? midi.portName(midi.outputs.value, midiOutputId) : ''))

function startMidi() {
  if (settings.value.midiInput) {
    stopMidiListening = midi.listen(settings.value.midiInputId, (note) => {
      if (!finished.value) scanner.press('midi', String(note))
    })
  }
  if (midiOutputId) audio.routeToMidi(midi.output(midiOutputId), settings.value.midiChannels, settings.value.midiDrumMap)
}

function stopMidi() {
  stopMidiListening()
  audio.routeToMidi(null)
}

const midiStatusText = computed(() => {
  if (!midiActive) return ''
  if (midi.status.value !== 'ready') return t('midi.notConnected')
  if (midiOutputId && !midiOutputName.value) return t('midi.outputMissing')
  return midiOutputName.value ? t('midi.playingOn', { device: midiOutputName.value }) : t('midi.ready')
})

// Camera switch: a held facial gesture presses like the switch does
const camera = useCameraSwitch()
const cameraCalibration = settings.value.cameraCalibration
const cameraActive = settings.value.cameraEnabled && !!cameraCalibration
let stopListening = () => {}

// Above a relaxed face, so the trigger always re-arms (see releaseLevel)
const cameraRelease = cameraCalibration ? releaseLevel(cameraCalibration) : 0
const gestureState = ref<GestureState>('loading')
const holdProgress = ref(0)
const cameraStream = shallowRef<MediaStream | null>(null)
const DETECTED_MS = 800 // how long "detected" stays shown after a press
let detectedUntil = 0

async function startCamera() {
  const trigger = new GestureTrigger(cameraCalibration!.threshold, settings.value.cameraHoldMs, cameraRelease)
  stopListening = camera.listen((score, time) => {
    if (score === null) {
      trigger.reset() // the face left the camera
      gestureState.value = 'no-face'
      holdProgress.value = 0
      return
    }
    if (trigger.update(score, time) && !finished.value) {
      scanner.press('camera')
      detectedUntil = time + DETECTED_MS
    }
    holdProgress.value = trigger.holdProgress(time)
    gestureState.value = time < detectedUntil
      ? 'detected'
      : !trigger.isArmed ? 'relax' : holdProgress.value > 0 ? 'holding' : 'ready'
  })
  await camera.start()
  cameraStream.value = camera.currentStream()
}

function stopCamera() {
  stopListening()
  if (cameraActive) camera.stop()
}

const cameraStatusText = computed(() => {
  if (!cameraActive) return ''
  return {
    off: '',
    loading: t('camera.loading'),
    ready: t('camera.ready'),
    'no-face': t('camera.noFace'),
    error: t('camera.error', { message: camera.errorMessage.value }),
  }[camera.status.value]
})

function isHighlighted(id: string) {
  return scanner.highlightedId.value === id && !scanner.paused.value
}
</script>

<template>
  <main class="session" @pointerdown="onPointer" @click="onTap">
    <!-- For screen-reader navigation; the layout stays the same -->
    <h1 class="sr-only">
      {{ t('session.pageTitle') }}
    </h1>
    <header class="top">
      <p class="who">
        {{ t('session.who', { id: settings.participant, condition: isAi ? t('session.conditionAi') : t('session.conditionDirect') }) }}
      </p>
      <p v-if="logErrors" class="log-error" role="alert">
        {{ t('session.logErrors', logErrors) }}
      </p>
      <p v-if="midiStatusText && !finished" class="device-status" :class="{ warning: midi.status.value !== 'ready' }" role="status">
        {{ midiStatusText }}
      </p>
      <p v-if="cameraActive && !finished && camera.status.value === 'error'" class="device-status warning" role="alert">
        {{ cameraStatusText }}
      </p>
      <p v-if="!finished" class="hint">
        {{ t('session.escHint') }}
      </p>
    </header>

    <div v-if="startError" class="start-error" role="alert">
      <p>{{ startError }}</p>
      <NuxtLink to="/" class="button">
        {{ t('session.backToSetup') }}
      </NuxtLink>
    </div>

    <template v-if="!finished && !startError">
      <div v-if="config" class="phrase-row">
        <PhraseView
          class="phrase-area"
          :events="phrase"
          :bar-length="config.bar_length"
          :phrase-length="settings.phraseLength"
          :bar-colors="isAi ? choiceIndices.map(i => i + 1) : []"
          :bar-drums="showDrums ? choiceDrums : []"
        />
        <div class="inputs">
          <InputFeedback
            :last-press="scanner.lastPress.value"
            :presses="scanner.pressCount.value"
            :ignored="scanner.ignoredCount.value"
            :gesture-name="t(`gestures.${settings.cameraGesture}`)"
          />
          <GestureMonitor
            v-if="cameraActive && camera.status.value !== 'error'"
            :stream="cameraStream"
            :show-video="settings.cameraPreview"
            :gesture-name="t(`gestures.${settings.cameraGesture}`)"
            :score="camera.score.value"
            :threshold="cameraCalibration!.threshold"
            :release="cameraRelease"
            :state="camera.status.value === 'loading' ? 'loading' : gestureState"
            :progress="holdProgress"
          />
        </div>
      </div>

      <section
        class="scan-target group options-group"
        :class="{ highlighted: isHighlighted('options') }"
        aria-labelledby="options-heading"
      >
        <h2 id="options-heading">
          <span class="scan-marker" aria-hidden="true">▶</span>{{ isAi ? t('session.options') : t('session.notes') }}
        </h2>
        <p v-if="loadingOptions" class="loading" role="status">
          {{ t('session.generating') }}
        </p>
        <ul class="options" :class="[isAi ? 'ai' : 'direct', `count-${options.length}`]">
          <li
            v-for="(option, i) in options"
            :key="i"
            class="scan-target option"
            :class="[{ highlighted: isHighlighted(`option-${i}`) }, isAi ? `pad colored color-${i + 1}` : '']"
            :aria-current="isHighlighted(`option-${i}`) ? 'true' : undefined"
            :aria-label="isAi ? t('session.optionAria', { n: i + 1, notes: describe(option) }) : optionLabel(option, i)"
          >
            <span class="option-label">
              <!-- On one line: no space between the marker and the label -->
              <span class="scan-marker" aria-hidden="true">▶</span><template v-if="isAi"><span class="option-name">{{ t('session.optionName') }}&nbsp;</span>{{ i + 1 }}</template><template v-else>{{ optionLabel(option, i) }}</template>
            </span>
            <div v-if="isAi" class="option-bar">
              <BarView :events="option" />
            </div>
            <div v-if="showDrums && optionDrums[i]" class="option-drums">
              <DrumGrid :hits="optionDrums[i]!" :steps="config!.bar_length" />
            </div>
          </li>
        </ul>
      </section>

      <section
        class="scan-target group controls-group"
        :class="{ highlighted: isHighlighted('controls') }"
        aria-labelledby="controls-heading"
      >
        <h2 id="controls-heading">
          <span class="scan-marker" aria-hidden="true">▶</span>{{ t('session.controls') }}
        </h2>
        <ul class="controls">
          <li
            v-for="control in controls"
            :key="control.id"
            class="scan-target control"
            :class="{ highlighted: isHighlighted(control.id) }"
            :aria-current="isHighlighted(control.id) ? 'true' : undefined"
          >
            <span class="scan-marker" aria-hidden="true">▶</span>{{ t(`session.${control.id}`) }}
          </li>
        </ul>
      </section>

      <!-- Announces the highlighted group or item to screen readers -->
      <p class="sr-only" aria-live="polite">
        {{ scanner.paused.value ? t('session.paused') : scanner.currentLabel.value }}
      </p>

      <div v-if="scanner.paused.value" class="paused" role="status">
        <p class="paused-title">
          {{ t('session.paused') }}
        </p>
        <p>{{ t('session.pressToContinue') }}</p>
      </div>
    </template>

    <section v-else-if="finished" class="done" aria-labelledby="done-heading">
      <h2 id="done-heading">
        {{ t('session.finished') }}
      </h2>
      <p class="summary">
        {{ t(isAi ? 'session.summaryBars' : 'session.summaryNotes', choices.length) }}
      </p>
      <PhraseView
        v-if="config && phrase.length"
        final
        :events="phrase"
        :bar-length="config.bar_length"
        :phrase-length="settings.phraseLength"
        :bar-colors="isAi ? choiceIndices.map(i => i + 1) : []"
        :bar-drums="showDrums ? choiceDrums : []"
      />
      <div class="done-actions">
        <button type="button" class="play" @click="playPhrase">
          {{ t('session.playPhrase') }}
        </button>
        <button type="button" class="secondary" :disabled="!phrase.length" @click="download('midi')">
          {{ t('session.downloadMidi') }}
        </button>
        <button type="button" class="secondary" :disabled="!phrase.length" @click="download('wav')">
          {{ t('session.downloadAudio') }}
        </button>
        <NuxtLink to="/" class="button secondary">
          {{ t('session.newSession') }}
        </NuxtLink>
      </div>
      <p class="download-status" role="status">
        {{ downloadStatus }}
      </p>
    </section>
  </main>
</template>

<style scoped>
.session {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: start;
  gap: 1.25rem;
  min-height: 100vh;
  padding: 1rem 1.5rem 2rem;
  user-select: none;
  touch-action: manipulation; /* no double-tap zoom, so taps respond at once */
}
.top {
  display: flex;
  align-items: baseline;
  gap: 0.5rem 1.5rem;
  flex-wrap: wrap;
}
.top p {
  margin: 0;
}
.who {
  font-weight: 700;
}
.hint {
  margin-left: auto !important;
  color: var(--muted);
}
.device-status {
  font-weight: 700;
}
.device-status.warning,
.log-error {
  color: var(--danger);
  font-weight: 700;
}
.start-error {
  padding: 1rem 1.25rem;
  border: 3px solid var(--danger);
  border-radius: var(--radius-panel);
  background: var(--surface);
  color: var(--danger);
  font-weight: 700;
}
.start-error .button {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
}
.phrase-row {
  display: flex;
  gap: 1rem;
  align-items: start;
  flex-wrap: wrap;
}
.phrase-area {
  flex: 1 1 20rem;
  min-width: 0;
}
.inputs {
  display: grid;
  gap: 0.5rem;
}
.loading {
  margin: 0 0 0.75rem;
  font-size: 1.25rem;
  font-weight: 700;
}

/* Groups: the panels the highlight steps through first */
.group {
  padding: 0.75rem 1.25rem 1.25rem;
}
/* Unlit groups sit on the room; lit ones take the global highlight (ink or neutral) */
.group:not(.highlighted) {
  background: transparent;
}
.group h2 {
  margin: 0 0 0.75rem;
  font-size: 1.35rem;
  font-weight: 800;
}
.options,
.controls {
  display: grid;
  gap: 1rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.options.ai {
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
}
/* Wide enough for the longest note label in any language ("Do agudo", "Silencio") */
.options.direct {
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr));
}
.options.direct .option {
  padding: 1rem 1rem 1rem 2.25rem;
  font-size: 1.4rem;
}
.option {
  padding: 1rem 1rem 1rem 2.75rem;
  font-size: 1.6rem;
  font-weight: 800;
}
/* Pads: the instrument. Unlit, white with a thick edge in their color; lit, filled with it */
.pad {
  border-width: 5px;
  border-radius: var(--radius-pad);
}
.pad:not(.highlighted) {
  border-color: var(--color);
  background: var(--surface);
  color: var(--color);
}
.option-bar {
  height: 7rem;
  margin-top: 0.5rem;
}
.option-drums {
  margin-top: 0.5rem;
  padding-top: 0.5rem;
  border-top: 2px solid currentColor;
}
/* Controls: quieter than the pads, still large targets */
.controls {
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr));
}
.control {
  padding: 0.6rem 0.75rem 0.6rem 2.5rem;
  border-width: 3px;
  border-radius: var(--radius-control);
  font-size: 1.3rem;
  font-weight: 700;
}
/* Item markers sit in the left padding, so they never push the label around */
.option .scan-marker,
.control .scan-marker {
  position: absolute;
  top: 1rem;
  left: 0.6rem;
  width: auto;
}
.control .scan-marker {
  top: 0.6rem;
}
/* Items inside a lit group keep their own look, so only one level looks active */
.group.highlighted .control:not(.highlighted) {
  border-color: var(--surface);
  box-shadow: none;
  background: var(--surface);
  color: var(--ink);
}
.group.highlighted .pad:not(.highlighted) {
  box-shadow: none;
  background: var(--surface);
  color: var(--color);
}
.group.highlighted .options.direct .option:not(.highlighted) {
  box-shadow: none;
  background: var(--surface);
  color: var(--ink);
}

.paused {
  position: fixed;
  inset: 0;
  display: grid;
  place-content: center;
  text-align: center;
  background: rgb(231 236 243 / 0.96);
  font-size: 1.5rem;
}
.paused-title {
  margin: 0;
  font-size: 3rem;
  font-weight: 800;
}

/* The end: the phrase the person made is the main thing on screen */
.done {
  display: grid;
  gap: 1.25rem;
  justify-items: start;
}
.done h2 {
  margin: 0;
  font-size: 2.5rem;
  font-weight: 800;
  line-height: 1.15;
}
.summary {
  margin: 0;
  font-size: 1.25rem;
  color: var(--muted);
}
.done-actions {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}
.done-actions .play {
  font-size: 1.25rem;
  padding: 0.75rem 1.75rem;
}
.done-actions .button {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
}
.download-status {
  min-height: 1.5em;
  margin: 0;
  color: var(--muted);
}

/* Phones: the whole instrument fits on one screen, so the lit item is in view without scrolling */
@media (max-width: 40rem) {
  .session {
    gap: 0.6rem;
    padding: 0.5rem 0.6rem;
  }
  .top {
    font-size: 0.85rem;
  }
  .hint {
    display: none; /* the Esc key is for a facilitator at a keyboard */
  }
  .phrase-row {
    gap: 0.5rem;
  }
  .inputs {
    width: 100%;
    min-width: 0;
  }
  .group {
    padding: 0.5rem 0.6rem 0.75rem;
  }
  .group h2 {
    margin-bottom: 0.3rem;
    font-size: 1rem;
  }
  .options,
  .controls {
    gap: 0.5rem;
  }
  .options.ai {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  /* Up to three pads fit side by side; each then shows only its number, large (the full name
     stays in its accessible label) */
  .options.ai.count-2,
  .options.ai.count-3 {
    grid-template-columns: repeat(auto-fit, minmax(0, 1fr));
  }
  .options.ai.count-3 .option-name {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  .options.ai.count-3 .option {
    font-size: 1.5rem;
    line-height: 1.1;
  }
  .options.direct {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .options.direct .option {
    padding: 0.6rem 0.4rem 0.6rem 1.6rem;
    font-size: 1.05rem;
  }
  .option {
    padding: 0.4rem 0.4rem 0.4rem 1.7rem;
    font-size: 1rem;
  }
  .pad {
    border-width: 4px;
  }
  .option-bar {
    height: 3rem;
    margin-top: 0.2rem;
  }
  .option-drums {
    margin-top: 0.25rem;
    padding-top: 0.25rem;
  }
  .option .scan-marker {
    top: 0.5rem;
    left: 0.4rem;
  }
  .controls {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .control {
    min-height: 2.75rem; /* 44 px, still a comfortable touch target */
    padding: 0.4rem 0.3rem 0.4rem 1.25rem;
    font-size: 0.9rem;
    line-height: 1.2;
    hyphens: auto;
    overflow-wrap: anywhere;
  }
  .control .scan-marker {
    top: 0.45rem;
    left: 0.25rem;
  }
  .done {
    gap: 1rem;
  }
  .done h2 {
    font-size: 1.75rem;
  }
  .done-actions {
    display: grid;
    width: 100%;
    gap: 0.6rem;
  }
  .done-actions .play,
  .done-actions button,
  .done-actions .button {
    width: 100%;
    justify-content: center;
  }
}
</style>
