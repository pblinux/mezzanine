<script setup lang="ts">
// Reaction-time test with the switch, to suggest a comfortable scan speed for this participant
import {
  ANTICIPATION_MS,
  CALIBRATION_TRIALS,
  TRIAL_TIMEOUT_MS,
  percentile,
  suggestScanMs,
} from '~/utils/calibration'

const { t } = useI18n()
const { seconds } = useMusicText()
useHead({ title: () => t('calibrate.pageTitle') })

const audio = useAudio()
const { settings, save } = useSettings()

type Phase = 'intro' | 'waiting' | 'lit' | 'done'
const phase = ref<Phase>('intro')
const reactions = ref<number[]>([])
const message = ref('')
let litAt = 0
let timer: ReturnType<typeof setTimeout> | undefined

const p90 = computed(() => (reactions.value.length ? percentile(reactions.value, 90) : 0))
const median = computed(() => (reactions.value.length ? percentile(reactions.value, 50) : 0))
const suggested = computed(() => suggestScanMs(reactions.value))

function nextTrial() {
  clearTimeout(timer)
  if (reactions.value.length >= CALIBRATION_TRIALS) {
    phase.value = 'done'
    message.value = t('calibrate.msgFinished')
    return
  }
  phase.value = 'waiting'
  // Random wait, so the light can't be anticipated
  timer = setTimeout(light, 1500 + Math.random() * 2000)
}

function light() {
  phase.value = 'lit'
  litAt = performance.now()
  audio.cue('step')
  message.value = t('calibrate.msgNow')
  timer = setTimeout(() => {
    message.value = t('calibrate.msgMissed')
    nextTrial()
  }, TRIAL_TIMEOUT_MS)
}

function press() {
  if (phase.value === 'intro') {
    message.value = t('calibrate.msgWait')
    nextTrial()
  }
  else if (phase.value === 'waiting') {
    message.value = t('calibrate.msgEarly')
    nextTrial() // restart this trial with a new wait
  }
  else if (phase.value === 'lit') {
    const reaction = performance.now() - litAt
    if (reaction < ANTICIPATION_MS) {
      message.value = t('calibrate.msgEarly')
    }
    else {
      reactions.value.push(Math.round(reaction))
      audio.cue('select')
      message.value = t('calibrate.msgCount', { done: reactions.value.length, total: CALIBRATION_TRIALS })
    }
    nextTrial()
  }
}

function onKey(event: KeyboardEvent) {
  if (phase.value === 'done') return
  if (event.key === ' ' || event.key === 'Enter') {
    event.preventDefault()
    if (!event.repeat) press()
  }
  else if (event.key === 'Escape') {
    navigateTo('/')
  }
}

// As in the session: a finger presses on a completed tap, so scrolling never presses
let lastPointer = ''

function onPointer(event: PointerEvent) {
  lastPointer = event.pointerType
  if (phase.value === 'done' || event.button !== 0 || event.pointerType === 'touch') return
  event.preventDefault()
  press()
}

function onTap() {
  if (phase.value === 'done' || lastPointer !== 'touch') return
  press()
}

async function finish(useSuggestion: boolean) {
  settings.value.calibration = {
    participant: settings.value.participant,
    reactionMs: reactions.value,
    p90Ms: p90.value,
    suggestedMs: suggested.value,
  }
  if (useSuggestion) settings.value.scanMs = suggested.value
  save()
  await navigateTo('/')
}

function repeat() {
  reactions.value = []
  phase.value = 'intro'
  message.value = ''
}

onMounted(() => {
  if (!audio.ready.value || !settings.value.participant) {
    navigateTo('/') // the setup page loads the sounds and sets the participant
    return
  }
  window.addEventListener('keydown', onKey)
  // Calibrate with the switch the person will use: a MIDI device's notes press too
  if (settings.value.midiInput) {
    stopMidi = midi.listen(settings.value.midiInputId, () => {
      if (phase.value !== 'done') press()
    })
  }
})

const midi = useMidi()
let stopMidi = () => {}

onBeforeUnmount(() => {
  clearTimeout(timer)
  window.removeEventListener('keydown', onKey)
  stopMidi()
})
</script>

<template>
  <main class="calibrate" @pointerdown="onPointer" @click="onTap">
    <header class="top">
      <span><strong>{{ t('calibrate.header') }}</strong> {{ t('session.forParticipant', { id: settings.participant }) }}</span>
      <span class="hint">{{ t('calibrate.escBack') }}</span>
    </header>

    <template v-if="phase !== 'done'">
      <h1>{{ t('calibrate.title') }}</h1>
      <p class="intro">
        {{ t('calibrate.intro', { n: CALIBRATION_TRIALS }) }}
        <template v-if="phase === 'intro'">
          {{ t('calibrate.begin') }}
        </template>
      </p>

      <div
        class="scan-target target"
        :class="{ highlighted: phase === 'lit' }"
        aria-hidden="true"
      >
        <span class="scan-marker">▶</span>{{ phase === 'lit' ? t('calibrate.now') : t('calibrate.wait') }}
      </div>

      <p class="progress">
        {{ t('calibrate.progress', { done: reactions.length, total: CALIBRATION_TRIALS }) }}
      </p>
    </template>

    <section v-else class="result" aria-labelledby="result-heading">
      <h1 id="result-heading">
        {{ t('calibrate.finished') }}
      </h1>
      <dl>
        <dt>{{ t('calibrate.median') }}</dt>
        <dd>{{ seconds(median) }}</dd>
        <dt>{{ t('calibrate.p90') }}</dt>
        <dd>{{ seconds(p90) }}</dd>
        <dt>{{ t('calibrate.suggested') }}</dt>
        <dd>{{ seconds(suggested) }} <span class="muted">({{ t('calibrate.current', { value: seconds(settings.scanMs) }) }})</span></dd>
      </dl>
      <div class="actions">
        <button type="button" @click="finish(true)">
          {{ t('calibrate.use', { value: seconds(suggested) }) }}
        </button>
        <button type="button" class="secondary" @click="finish(false)">
          {{ t('calibrate.keep', { value: seconds(settings.scanMs) }) }}
        </button>
        <button type="button" class="secondary" @click="repeat">
          {{ t('calibrate.repeat') }}
        </button>
      </div>
    </section>

    <p class="sr-only" aria-live="assertive">
      {{ message }}
    </p>
  </main>
</template>

<style scoped>
.calibrate {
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
h1 {
  margin: 0;
  font-size: 2rem;
}
.intro {
  margin: 0;
  font-size: 1.25rem;
}
.target {
  display: grid;
  place-items: center;
  grid-auto-flow: column;
  justify-content: center;
  min-height: 16rem;
  font-size: 3rem;
  font-weight: 800;
}
.target .scan-marker {
  width: auto;
  margin-right: 0.5em;
}
.progress {
  margin: 0;
  font-size: 1.25rem;
  color: var(--muted);
}
.result {
  max-width: 40rem;
  padding: 1.5rem;
  border: 3px solid var(--border);
  border-radius: var(--radius-panel);
  background: var(--surface);
}
dl {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 0.5rem 1.5rem;
  font-size: 1.15rem;
}
dt {
  font-weight: 600;
}
dd {
  margin: 0;
}
.muted {
  color: var(--muted);
}
.actions {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}
</style>
