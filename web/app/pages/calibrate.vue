<script setup lang="ts">
// Reaction-time test with the switch, to suggest a comfortable scan speed for this participant
import {
  ANTICIPATION_MS,
  CALIBRATION_TRIALS,
  TRIAL_TIMEOUT_MS,
  percentile,
  suggestScanMs,
} from '~/utils/calibration'

useHead({ title: 'Mezzanine · Calibrate' })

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
const seconds = (ms: number) => `${(ms / 1000).toFixed(1)} s`

function nextTrial() {
  clearTimeout(timer)
  if (reactions.value.length >= CALIBRATION_TRIALS) {
    phase.value = 'done'
    message.value = 'Calibration finished.'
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
  message.value = 'Press now.'
  timer = setTimeout(() => {
    message.value = 'No press this time. Next one coming.'
    nextTrial()
  }, TRIAL_TIMEOUT_MS)
}

function press() {
  if (phase.value === 'intro') {
    message.value = 'Wait for the box to light up.'
    nextTrial()
  }
  else if (phase.value === 'waiting') {
    message.value = 'Too early: wait for the light.'
    nextTrial() // restart this trial with a new wait
  }
  else if (phase.value === 'lit') {
    const reaction = performance.now() - litAt
    if (reaction < ANTICIPATION_MS) {
      message.value = 'Too early: wait for the light.'
    }
    else {
      reactions.value.push(Math.round(reaction))
      audio.cue('select')
      message.value = `${reactions.value.length} of ${CALIBRATION_TRIALS}.`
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

function onPointer(event: PointerEvent) {
  if (phase.value === 'done' || event.button !== 0) return
  event.preventDefault()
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
})

onBeforeUnmount(() => {
  clearTimeout(timer)
  window.removeEventListener('keydown', onKey)
})
</script>

<template>
  <main class="calibrate" @pointerdown="onPointer">
    <header class="top">
      <span>Participant <strong>{{ settings.participant }}</strong> · Scan speed calibration</span>
      <span class="hint">Esc goes back</span>
    </header>

    <template v-if="phase !== 'done'">
      <h1>Press the switch when the box lights up</h1>
      <p class="intro">
        {{ CALIBRATION_TRIALS }} times. The box stays lit until you press, and a sound tells you
        when it lights up.
        <template v-if="phase === 'intro'">
          Press the switch to begin.
        </template>
      </p>

      <div
        class="scan-target target"
        :class="{ highlighted: phase === 'lit' }"
        aria-hidden="true"
      >
        <span class="scan-marker">▶</span>{{ phase === 'lit' ? 'Now!' : 'Wait…' }}
      </div>

      <p class="progress">
        {{ reactions.length }} of {{ CALIBRATION_TRIALS }}
      </p>
    </template>

    <section v-else class="result" aria-labelledby="result-heading">
      <h1 id="result-heading">
        Calibration finished
      </h1>
      <dl>
        <dt>Typical reaction (median)</dt>
        <dd>{{ seconds(median) }}</dd>
        <dt>90% of reactions within</dt>
        <dd>{{ seconds(p90) }}</dd>
        <dt>Suggested time per item</dt>
        <dd>{{ seconds(suggested) }} <span class="muted">(current: {{ seconds(settings.scanMs) }})</span></dd>
      </dl>
      <div class="actions">
        <button type="button" @click="finish(true)">
          Use {{ seconds(suggested) }}
        </button>
        <button type="button" class="secondary" @click="finish(false)">
          Keep {{ seconds(settings.scanMs) }}
        </button>
        <button type="button" class="secondary" @click="repeat">
          Repeat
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
  border-radius: var(--radius);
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
