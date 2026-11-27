<script setup lang="ts">
// Live feedback for the camera switch during a session: what the camera sees, how strong the
// gesture is against the threshold, and whether it is ready, being held, or has pressed
export type GestureState = 'loading' | 'no-face' | 'relax' | 'ready' | 'holding' | 'detected'

const props = defineProps<{
  stream: MediaStream | null
  showVideo: boolean
  gestureName: string
  /** Scores from 0 to 1. */
  score: number
  threshold: number
  release: number
  state: GestureState
  /** Share of the hold time reached, from 0 to 1. */
  progress: number
}>()

const { t } = useI18n()
const video = ref<HTMLVideoElement | null>(null)
const percent = (value: number) => Math.round(value * 100)

watchEffect(() => {
  if (video.value) video.value.srcObject = props.stream
})

const stateText = computed(() => ({
  'loading': t('camera.loading'),
  'no-face': t('camera.noFace'),
  'relax': t('gestureMonitor.relax'),
  'ready': t('gestureMonitor.ready', { gesture: props.gestureName }),
  'holding': t('gestureMonitor.holding'),
  'detected': t('gestureMonitor.detected'),
}[props.state]))
</script>

<template>
  <section class="monitor" :class="`state-${state}`" aria-labelledby="monitor-heading">
    <h2 id="monitor-heading" class="sr-only">
      {{ t('gestureMonitor.heading') }}
    </h2>
    <video
      v-if="showVideo"
      ref="video"
      class="preview"
      autoplay
      muted
      playsinline
      aria-hidden="true"
    />
    <div class="readout">
      <p class="state">
        <span class="marker" aria-hidden="true">{{ state === 'detected' ? '✓' : state === 'holding' ? '…' : state === 'ready' ? '●' : '○' }}</span>
        {{ stateText }}
      </p>
      <div class="meter" aria-hidden="true">
        <div class="meter-fill" :style="{ width: `${percent(score)}%` }" />
        <div class="meter-release" :style="{ left: `${percent(release)}%` }" />
        <div class="meter-threshold" :style="{ left: `${percent(threshold)}%` }" />
      </div>
      <div class="hold" aria-hidden="true">
        <div class="hold-fill" :style="{ width: `${percent(progress)}%` }" />
      </div>
      <p class="numbers">
        {{ t('camera.meterValueThreshold', { score: percent(score), threshold: percent(threshold) }) }}
      </p>
    </div>
  </section>
</template>

<style scoped>
.monitor {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  padding: 0.5rem 0.75rem;
  border: 3px solid var(--border);
  border-radius: var(--radius-panel);
  background: var(--surface);
}
.preview {
  width: 9rem;
  border-radius: 0.5rem;
  background: #000;
  transform: scaleX(-1); /* a mirror, as people expect to see themselves */
}
.readout {
  display: grid;
  gap: 0.35rem;
  min-width: 13rem;
}
.state {
  margin: 0;
  font-weight: 700;
}
.marker {
  display: inline-block;
  width: 1.25em;
}
/* The state is always in words; the border only repeats it */
.state-detected {
  border-color: var(--text);
}
.state-no-face .state,
.state-relax .state {
  color: var(--danger);
}
.meter {
  position: relative;
  height: 1.25rem;
  border: 2px solid var(--text);
  border-radius: 0.35rem;
  background: var(--bg);
  overflow: hidden;
}
.meter-fill {
  height: 100%;
  background: var(--accent);
}
.meter-threshold,
.meter-release {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 3px;
  margin-left: -1.5px;
}
.meter-threshold {
  background: var(--danger);
}
.meter-release {
  background: repeating-linear-gradient(var(--text) 0 3px, transparent 3px 6px);
}
.hold {
  height: 0.5rem;
  border-radius: 0.25rem;
  background: var(--bg);
  overflow: hidden;
}
.hold-fill {
  height: 100%;
  background: var(--text);
}
.numbers {
  margin: 0;
  color: var(--muted);
  font-size: 0.85rem;
  font-variant-numeric: tabular-nums;
}

/* Phones: a small preview and the meter on one compact row */
@media (max-width: 40rem) {
  .monitor {
    gap: 0.5rem;
    padding: 0.3rem 0.5rem;
    border-width: 2px;
  }
  .preview {
    width: 3.5rem;
    flex: none;
  }
  .readout {
    flex: 1;
    min-width: 0;
    gap: 0.2rem;
  }
  .state {
    font-size: 0.9rem;
  }
  .meter {
    height: 0.9rem;
  }
  .numbers {
    display: none;
  }
}
</style>
