<script setup lang="ts">
// Camera switch setup: measure the relaxed face and the gesture, set the threshold, try it out
import { calibrateGesture, GestureTrigger, releaseLevel } from '~/utils/gesture'

const { t } = useI18n()
useHead({ title: () => t('camera.pageTitle') })

const audio = useAudio()
const camera = useCameraSwitch()
const { settings, save } = useSettings()

const PHASE_SECONDS = 3
type Phase = 'idle' | 'rest' | 'gesture' | 'result' | 'failed'
const phase = ref<Phase>('idle')
const countdown = ref(0)
const result = ref<{ rest: number, peak: number, threshold: number } | null>(null)
const detections = ref(0)
const lit = ref(false)
const preview = ref<HTMLVideoElement | null>(null)

let restScores: number[] = []
let gestureScores: number[] = []
let tester: GestureTrigger | null = null
let timer: ReturnType<typeof setInterval> | undefined
let unlit: ReturnType<typeof setTimeout> | undefined

const gestureName = computed(() => t(`gestures.${settings.value.cameraGesture}`))
const percent = (value: number) => Math.round(value * 100)
const threshold = computed(() => result.value?.threshold ?? settings.value.cameraCalibration?.threshold ?? null)

const statusText = computed(() => ({
  off: '',
  loading: t('camera.loading'),
  ready: t('camera.ready'),
  'no-face': t('camera.noFace'),
  error: t('camera.error', { message: camera.errorMessage.value }),
}[camera.status.value]))

const stopListening = camera.listen((score, time) => {
  if (score === null) {
    tester?.reset()
    return
  }
  if (phase.value === 'rest') restScores.push(score)
  else if (phase.value === 'gesture') gestureScores.push(score)
  else if (phase.value === 'result' && tester?.update(score, time)) {
    detections.value++
    audio.cue('select')
    lit.value = true
    clearTimeout(unlit)
    unlit = setTimeout(() => { lit.value = false }, 700)
  }
})

function runPhase(next: Phase, done: () => void) {
  phase.value = next
  countdown.value = PHASE_SECONDS
  audio.cue('step')
  clearInterval(timer)
  timer = setInterval(() => {
    if (--countdown.value <= 0) {
      clearInterval(timer)
      done()
    }
  }, 1000)
}

function calibrate() {
  restScores = []
  gestureScores = []
  result.value = null
  detections.value = 0
  runPhase('rest', () => runPhase('gesture', () => {
    result.value = calibrateGesture(restScores, gestureScores)
    if (result.value) {
      tester = new GestureTrigger(result.value.threshold, settings.value.cameraHoldMs, releaseLevel(result.value))
      tester.reset() // the face must relax first, so the gesture just measured doesn't count
      phase.value = 'result'
      audio.cue('select')
    }
    else {
      phase.value = 'failed'
    }
  }))
}

async function saveAndBack() {
  if (!result.value) return
  settings.value.cameraCalibration = {
    participant: settings.value.participant,
    gesture: settings.value.cameraGesture,
    ...result.value,
  }
  save()
  await navigateTo('/')
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape') navigateTo('/')
}

onMounted(async () => {
  if (!audio.ready.value || !settings.value.participant) {
    await navigateTo('/')
    return
  }
  window.addEventListener('keydown', onKey)
  await camera.start()
  if (preview.value) preview.value.srcObject = camera.currentStream()
})

onBeforeUnmount(() => {
  clearInterval(timer)
  clearTimeout(unlit)
  stopListening()
  window.removeEventListener('keydown', onKey)
  camera.stop()
})
</script>

<template>
  <main class="camera">
    <header class="top">
      <span><strong>{{ t('camera.header') }}</strong> {{ t('session.forParticipant', { id: settings.participant }) }}</span>
      <span class="hint">{{ t('calibrate.escBack') }}</span>
    </header>

    <h1>{{ t('camera.title', { gesture: gestureName }) }}</h1>
    <p class="intro">
      {{ t('camera.intro') }}
    </p>
    <p class="status" :class="{ warning: camera.status.value === 'no-face' || camera.status.value === 'error' }" role="status">
      {{ statusText }}
    </p>

    <div class="layout">
      <video
        ref="preview"
        class="preview"
        autoplay
        muted
        playsinline
        :aria-label="t('camera.preview')"
      />

      <section class="panel" aria-labelledby="meter-label">
        <p id="meter-label" class="meter-label">
          {{ t('camera.meter') }}
        </p>
        <div
          class="meter"
          role="meter"
          aria-labelledby="meter-label"
          aria-valuemin="0"
          aria-valuemax="100"
          :aria-valuenow="percent(camera.score.value)"
        >
          <div class="meter-fill" :style="{ width: `${percent(camera.score.value)}%` }" />
          <div v-if="threshold !== null" class="meter-threshold" :style="{ left: `${percent(threshold)}%` }" />
        </div>
        <p class="meter-text">
          {{ threshold === null
            ? t('camera.meterValue', { score: percent(camera.score.value) })
            : t('camera.meterValueThreshold', { score: percent(camera.score.value), threshold: percent(threshold) }) }}
        </p>

        <div class="step">
          <template v-if="phase === 'idle'">
            <button type="button" :disabled="camera.status.value !== 'ready'" @click="calibrate">
              {{ t('camera.start') }}
            </button>
          </template>
          <p v-else-if="phase === 'rest'" class="instruction" aria-live="assertive">
            {{ t('camera.rest', { n: countdown }) }}
          </p>
          <p v-else-if="phase === 'gesture'" class="instruction" aria-live="assertive">
            {{ t('camera.gesture', { gesture: gestureName, n: countdown }) }}
          </p>
          <template v-else-if="phase === 'result' && result">
            <p class="instruction" role="status">
              {{ t('camera.result', { threshold: percent(result.threshold) }) }}
            </p>
            <p>{{ t('camera.test') }}</p>
            <div class="scan-target test-box" :class="{ highlighted: lit }" aria-hidden="true">
              <span class="scan-marker">▶</span>{{ t('camera.detected', detections) }}
            </div>
            <p class="sr-only" aria-live="polite">
              {{ t('camera.detected', detections) }}
            </p>
          </template>
          <p v-else-if="phase === 'failed'" class="instruction warning" role="alert">
            {{ t('camera.tooClose') }}
          </p>
        </div>

        <div class="actions">
          <button v-if="phase === 'result'" type="button" @click="saveAndBack">
            {{ t('camera.save') }}
          </button>
          <button v-if="phase === 'result' || phase === 'failed'" type="button" class="secondary" @click="calibrate">
            {{ t('calibrate.repeat') }}
          </button>
          <NuxtLink to="/" class="button secondary">
            {{ t('session.backToSetup') }}
          </NuxtLink>
        </div>
      </section>
    </div>
  </main>
</template>

<style scoped>
.camera {
  display: grid;
  align-content: start;
  gap: 1rem;
  min-height: 100vh;
  padding: 1rem 1.5rem 2rem;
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
  font-size: 1.15rem;
  max-width: 50rem;
}
.status {
  margin: 0;
  min-height: 1.5em;
  font-weight: 600;
}
.warning {
  color: var(--danger);
}
.layout {
  display: grid;
  grid-template-columns: minmax(16rem, 28rem) minmax(18rem, 1fr);
  gap: 1.5rem;
  align-items: start;
}
@media (max-width: 50rem) {
  .layout {
    grid-template-columns: 1fr;
  }
}
.preview {
  width: 100%;
  border: 4px solid var(--border);
  border-radius: var(--radius-panel);
  background: #000;
  transform: scaleX(-1); /* a mirror, as people expect to see themselves */
}
.panel {
  display: grid;
  gap: 0.75rem;
  padding: 1.25rem;
  border: 3px solid var(--border);
  border-radius: var(--radius-panel);
  background: var(--surface);
}
.meter-label {
  margin: 0;
  font-weight: 700;
}
.meter {
  position: relative;
  height: 2rem;
  border: 3px solid var(--text);
  border-radius: 0.5rem;
  background: var(--bg);
  overflow: hidden;
}
.meter-fill {
  height: 100%;
  background: var(--accent);
}
.meter-threshold {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 4px;
  margin-left: -2px;
  background: var(--danger);
}
.meter-text {
  margin: 0;
  font-variant-numeric: tabular-nums;
}
.step {
  min-height: 6rem;
}
.instruction {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
}
.test-box {
  display: grid;
  place-items: center;
  grid-auto-flow: column;
  justify-content: center;
  min-height: 6rem;
  font-size: 1.5rem;
  font-weight: 800;
}
.test-box .scan-marker {
  width: auto;
  margin-right: 0.5em;
}
.actions {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}
.actions .button {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
}
</style>
