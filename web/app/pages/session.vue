<script setup lang="ts">
// The core loop: scan the options and controls with one switch, build the phrase, log every action
import type { RoundAction } from '~/composables/useApi'
import type { ScanGroup, ScanItem } from '~/composables/useScanner'
import { describeEvents, noteName, stepSeconds, totalSteps, type Chord, type NoteEvent } from '~/utils/music'
import { Stopwatch } from '~/utils/stopwatch'

useHead({ title: 'Mezzanine · Session' })

const api = useApi()
const audio = useAudio()
const serverConfig = useServerConfig()
const { settings } = useSettings()

const config = serverConfig.value
const isAi = settings.value.condition === 'ai'
const secondsPerStep = config ? stepSeconds(settings.value.bpm, config.steps_per_beat) : 0

const sessionId = ref('')
/** Every choice made: a bar in the AI condition, a single note in the direct one. */
const choices = ref<NoteEvent[][]>([])
const options = ref<NoteEvent[][]>([])
/** Accompaniment of each AI option, one chord per half-bar. */
const optionChords = ref<Chord[][]>([])
const halfBar = config ? config.bar_length / 2 : 8
const finished = ref(false)
const logErrors = ref(0)
const startError = ref('')
const phrase = computed(() => choices.value.flat())

const clock = new Stopwatch()
let roundIndex = 0

function optionLabel(option: NoteEvent[], index: number) {
  return isAi ? `Option ${index + 1}` : noteName(option[0]!.pitch)
}

const CONTROLS: { id: string, label: string, aiOnly?: boolean }[] = [
  { id: 'listen', label: 'Listen to the phrase' },
  { id: 'regenerate', label: 'New options', aiOnly: true },
  { id: 'undo', label: 'Undo' },
  { id: 'pause', label: 'Pause' },
  { id: 'finish', label: 'Finish' },
]
const controls = CONTROLS.filter(c => isAi || !c.aiOnly)

const groups = computed<ScanGroup[]>(() => [
  {
    id: 'options',
    label: isAi ? 'Options' : 'Notes',
    items: options.value.map((option, i): ScanItem => ({
      id: `option-${i}`,
      label: optionLabel(option, i),
      onHighlight: () => {
        audio.play(option, secondsPerStep, settings.value.accompaniment ? optionChords.value[i] : [], halfBar)
      },
      // Keep an AI option highlighted until its whole bar has sounded
      minMs: isAi ? totalSteps(option) * secondsPerStep * 1000 + 400 : 0,
    })),
  },
  { id: 'controls', label: 'Controls', items: controls.map(c => ({ id: c.id, label: c.label })) },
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
  }
  clock.reset()
  api.logRound(sessionId.value, round).catch(() => { logErrors.value++ })
}

async function loadOptions() {
  if (isAi) {
    const response = await api.candidates(
      phrase.value,
      settings.value.candidates,
      settings.value.scale,
      settings.value.phraseLength,
    )
    options.value = response.candidates
    optionChords.value = response.chords
  }
  else {
    options.value = config!.direct_options[settings.value.scale].map(note => [note])
  }
}

/** Play the whole phrase, over its chords when accompaniment is on. */
async function playPhrase() {
  let chords: Chord[] = []
  if (settings.value.accompaniment) {
    try {
      chords = await api.harmonize(phrase.value)
    }
    catch {
      // Without the API the phrase still plays, just without chords
    }
  }
  await audio.play(phrase.value, secondsPerStep, chords, halfBar)
}

async function onSelect(group: ScanGroup, item: ScanItem, pressLatency: number) {
  if (group.id === 'options') {
    const index = group.items.indexOf(item)
    log('select', index, pressLatency)
    choices.value.push(options.value[index]!)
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

function onKey(event: KeyboardEvent) {
  if (finished.value) return
  if (event.key === ' ' || event.key === 'Enter') {
    event.preventDefault()
    if (!event.repeat) scanner.press()
  }
  else if (event.key === 'Escape' && !scanner.paused.value) {
    // Facilitator shortcut, so a session can always be paused from the keyboard
    log('pause')
    clock.pause()
    scanner.pause()
  }
}

function onPointer(event: PointerEvent) {
  if (finished.value || event.button !== 0) return
  event.preventDefault()
  scanner.press()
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
    startError.value = 'Couldn\'t start the session. Check that the API is running, then go back and try again.'
    return
  }
  window.addEventListener('keydown', onKey)
  clock.reset()
  scanner.start()
})

onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

function isHighlighted(id: string) {
  return scanner.highlightedId.value === id && !scanner.paused.value
}
</script>

<template>
  <main class="session" @pointerdown="onPointer">
    <header class="top">
      <span>Participant <strong>{{ settings.participant }}</strong> · {{ isAi ? 'AI' : 'Direct' }}</span>
      <span v-if="logErrors" class="log-error" role="alert">
        {{ logErrors }} log write(s) failed. Check the API.
      </span>
      <span v-else class="hint">Esc pauses</span>
    </header>

    <div v-if="startError" class="start-error" role="alert">
      <p>{{ startError }}</p>
      <NuxtLink to="/" class="button">
        Back to setup
      </NuxtLink>
    </div>

    <div v-if="config" class="phrase-area">
      <PhraseView :events="phrase" :bar-length="config.bar_length" :phrase-length="settings.phraseLength" />
    </div>

    <template v-if="!finished && !startError">
      <section
        class="scan-target group"
        :class="{ highlighted: isHighlighted('options') }"
        aria-labelledby="options-heading"
      >
        <h2 id="options-heading">
          <span class="scan-marker" aria-hidden="true">▶</span>{{ isAi ? 'Options' : 'Notes' }}
        </h2>
        <ul class="options" :class="isAi ? 'ai' : 'direct'">
          <li
            v-for="(option, i) in options"
            :key="i"
            class="scan-target option"
            :class="{ highlighted: isHighlighted(`option-${i}`) }"
            :aria-current="isHighlighted(`option-${i}`) ? 'true' : undefined"
            :aria-label="isAi ? `Option ${i + 1}: ${describeEvents(option)}` : optionLabel(option, i)"
          >
            <span class="option-label">
              <span class="scan-marker" aria-hidden="true">▶</span>{{ optionLabel(option, i) }}
            </span>
            <div v-if="isAi" class="option-bar">
              <BarView :events="option" />
            </div>
          </li>
        </ul>
      </section>

      <section
        class="scan-target group"
        :class="{ highlighted: isHighlighted('controls') }"
        aria-labelledby="controls-heading"
      >
        <h2 id="controls-heading">
          <span class="scan-marker" aria-hidden="true">▶</span>Controls
        </h2>
        <ul class="controls">
          <li
            v-for="control in controls"
            :key="control.id"
            class="scan-target control"
            :class="{ highlighted: isHighlighted(control.id) }"
            :aria-current="isHighlighted(control.id) ? 'true' : undefined"
          >
            <span class="scan-marker" aria-hidden="true">▶</span>{{ control.label }}
          </li>
        </ul>
      </section>

      <!-- Announces the highlighted group or item to screen readers -->
      <p class="sr-only" aria-live="polite">
        {{ scanner.paused.value ? 'Paused' : scanner.currentLabel.value }}
      </p>

      <div v-if="scanner.paused.value" class="paused" role="status">
        <p class="paused-title">
          Paused
        </p>
        <p>Press the switch to continue.</p>
      </div>
    </template>

    <section v-else class="done" aria-labelledby="done-heading">
      <h2 id="done-heading">
        Session finished
      </h2>
      <p>The phrase has {{ choices.length }} {{ isAi ? 'bar(s)' : 'note(s)' }}.</p>
      <div class="done-actions">
        <button type="button" @click="playPhrase">
          Play the phrase
        </button>
        <NuxtLink to="/" class="button secondary">
          New session
        </NuxtLink>
      </div>
    </section>
  </main>
</template>

<style scoped>
.session {
  display: grid;
  align-content: start;
  gap: 1.25rem;
  min-height: 100vh;
  padding: 1rem 1.5rem 2rem;
  user-select: none;
}
.top {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  color: var(--muted);
}
.start-error {
  padding: 1rem 1.25rem;
  border: 3px solid var(--danger);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--danger);
  font-weight: 600;
}
.start-error .button {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
}
.log-error {
  color: var(--danger);
  font-weight: 700;
}
.group {
  padding: 1rem 1.25rem 1.25rem;
}
.group h2 {
  margin: 0 0 0.75rem;
  font-size: 1.5rem;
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
.options.direct {
  grid-template-columns: repeat(auto-fit, minmax(6rem, 1fr));
}
.options.direct .option {
  padding-left: 2.25rem;
  font-size: 1.4rem;
  white-space: nowrap;
}
.controls {
  grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
}
.option,
.control {
  padding: 1rem 1rem 1rem 2.75rem;
  font-size: 1.6rem;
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
.option-bar {
  height: 6rem;
  margin-top: 0.5rem;
}
/* An item inside a highlighted group keeps its own colors, so only one level looks active */
.group.highlighted .scan-target:not(.highlighted) {
  border-color: var(--surface);
  box-shadow: none;
  background: var(--surface);
  color: var(--text);
}

.paused {
  position: fixed;
  inset: 0;
  display: grid;
  place-content: center;
  text-align: center;
  background: rgb(244 241 234 / 0.96);
  font-size: 1.5rem;
}
.paused-title {
  margin: 0;
  font-size: 3rem;
  font-weight: 800;
}
.done {
  padding: 1.5rem;
  border: 3px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
}
.done h2 {
  margin-top: 0;
}
.done-actions {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}
.done-actions .button {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
}
</style>
