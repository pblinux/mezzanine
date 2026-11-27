<script setup lang="ts">
// What the switch just did: which input pressed, and whether the press counted or was ignored
// (and why), so a person and a facilitator can see why a press didn't count
import type { PressRecord } from '~/composables/useScanner'

const props = defineProps<{
  lastPress: PressRecord | null
  /** Presses so far, counted or not. */
  presses: number
  ignored: number
  gestureName: string
}>()

const { t } = useI18n()

const source = computed(() => {
  const press = props.lastPress
  if (!press) return ''
  if (press.input === 'camera') return t('inputFeedback.camera', { gesture: props.gestureName })
  if (press.input === 'midi') return t('inputFeedback.midi', { note: press.detail })
  return t(`inputFeedback.${press.detail || 'click'}`)
})

const outcome = computed(() => {
  const press = props.lastPress
  if (!press) return ''
  if (press.ignored === 'tooSoon') return t('inputFeedback.tooSoon', { ms: press.sinceMs })
  if (press.ignored === 'busy') return t('inputFeedback.busy')
  return t('inputFeedback.counted')
})
</script>

<template>
  <section class="feedback" :class="{ ignored: lastPress?.ignored }" aria-labelledby="feedback-heading">
    <h2 id="feedback-heading" class="label">
      {{ t('inputFeedback.heading') }}
    </h2>
    <p v-if="lastPress" class="press">
      <span class="marker" aria-hidden="true">{{ lastPress.ignored ? '✗' : '✓' }}</span>
      <strong>{{ source }}</strong>: {{ outcome }}
    </p>
    <p v-else class="press">
      {{ t('inputFeedback.waiting') }}
    </p>
    <p class="count">
      {{ t('inputFeedback.count', { presses, ignored }) }}
    </p>
  </section>
</template>

<style scoped>
.feedback {
  padding: 0.5rem 0.75rem;
  border: 3px solid var(--border);
  border-radius: var(--radius-panel);
  background: var(--surface);
  min-width: 16rem;
}
.label {
  margin: 0;
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--muted);
}
.press {
  margin: 0.15rem 0 0;
  font-size: 1.05rem;
}
.marker {
  display: inline-block;
  width: 1.25em;
  font-weight: 800;
}
/* Ignored presses are told in words; the color only repeats it */
.ignored .press {
  color: var(--danger);
}
.count {
  margin: 0.15rem 0 0;
  color: var(--muted);
  font-size: 0.85rem;
  font-variant-numeric: tabular-nums;
}

/* Phones: one line, the last press only */
@media (max-width: 40rem) {
  .feedback {
    display: flex;
    align-items: baseline;
    gap: 0.5rem;
    min-width: 0;
    padding: 0;
    border: 0;
    background: transparent;
  }
  .label,
  .count {
    display: none;
  }
  .press {
    margin: 0;
    font-size: 0.9rem;
  }
}
</style>
