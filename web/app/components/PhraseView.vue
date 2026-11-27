<script setup lang="ts">
import { totalSteps, type NoteEvent } from '~/utils/music'

const props = defineProps<{
  events: NoteEvent[]
  barLength: number
  phraseLength: number
  /** Color number (1–4) of each bar, from the option it was chosen from; none for plain bars. */
  barColors?: number[]
}>()

const { t } = useI18n()
const { describe } = useMusicText()

/** The bar being built now (1-based), or null once the phrase is complete. */
const currentBar = computed(() => {
  const bar = Math.floor(totalSteps(props.events) / props.barLength) + 1
  return bar <= props.phraseLength ? bar : null
})

/** Split the phrase into bars for display; the last one may be incomplete. */
const bars = computed(() => {
  const result: NoteEvent[][] = []
  let bar: NoteEvent[] = []
  let filled = 0
  for (const event of props.events) {
    bar.push(event)
    filled += event.duration
    if (filled >= props.barLength) {
      result.push(bar)
      bar = []
      filled = 0
    }
  }
  if (bar.length) result.push(bar)
  return result
})
</script>

<template>
  <section class="phrase" aria-labelledby="phrase-heading">
    <h2 id="phrase-heading">
      {{ t('phrase.heading') }}
      <span class="progress">
        · {{ currentBar ? t('phrase.barOf', { bar: currentBar, total: phraseLength }) : t('phrase.barsDone', { total: phraseLength }) }}
      </span>
    </h2>
    <p v-if="!events.length" class="empty">
      {{ t('phrase.empty') }}
    </p>
    <ol v-else class="bars">
      <li
        v-for="(bar, i) in bars"
        :key="i"
        class="bar"
        :class="barColors?.[i] ? `colored color-${barColors[i]}` : ''"
        :aria-label="t('phrase.barAria', { n: i + 1, notes: describe(bar) })"
      >
        <BarView :events="bar" :steps="barLength" />
      </li>
    </ol>
  </section>
</template>

<style scoped>
.phrase h2 {
  margin: 0 0 0.5rem;
  font-size: 1.25rem;
}
.progress {
  font-weight: 400;
  color: var(--muted);
}
.empty {
  margin: 0;
  font-size: 1.25rem;
  color: var(--muted);
}
.bars {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.bar.colored {
  border-color: var(--color);
  background: var(--tint);
  color: var(--color);
}
.bar {
  width: 9rem;
  height: 4rem;
  padding: 0.25rem;
  border: 2px solid var(--border);
  border-radius: 0.5rem;
  background: var(--surface);
}
</style>
