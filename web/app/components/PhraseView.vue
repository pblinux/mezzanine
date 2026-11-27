<script setup lang="ts">
// The phrase as a tape of bar slots: chosen bars in the color of the pad they came from, and
// empty slots for the bars still to come, so the progress is visible at a glance
import { totalSteps, type DrumHit, type NoteEvent } from '~/utils/music'

const props = defineProps<{
  events: NoteEvent[]
  barLength: number
  phraseLength: number
  /** Color number (1–4) of each bar, from the option it was chosen from; none for plain bars. */
  barColors?: number[]
  /** The drums of each bar, shown under its notes when given. */
  barDrums?: DrumHit[][]
  /** The finished phrase, at the end of the session: larger, with no slots or progress left. */
  final?: boolean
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

/** Empty slots up to the phrase length (none once the person goes past it). */
const emptySlots = computed(() => (props.final ? 0 : Math.max(0, props.phraseLength - bars.value.length)))
</script>

<template>
  <section class="phrase" :class="{ final }" aria-labelledby="phrase-heading">
    <div class="heading">
      <!-- At the end the page title already says what this is; keep the heading for screen readers -->
      <h2 id="phrase-heading" :class="{ 'sr-only': final }">
        {{ t('phrase.heading') }}
      </h2>
      <p v-if="!final" class="progress">
        {{ currentBar ? t('phrase.barOf', { bar: currentBar, total: phraseLength }) : t('phrase.barsDone', { total: phraseLength }) }}
      </p>
    </div>
    <ol class="tape">
      <li
        v-for="(bar, i) in bars"
        :key="i"
        class="slot filled"
        :class="barColors?.[i] ? `colored color-${barColors[i]}` : ''"
        :aria-label="t('phrase.barAria', { n: i + 1, notes: describe(bar) })"
      >
        <div class="slot-notes">
          <BarView :events="bar" :steps="barLength" />
        </div>
        <DrumGrid v-if="barDrums?.[i]" class="slot-drums" :hits="barDrums[i]!" :steps="barLength" />
      </li>
      <li
        v-for="n in emptySlots"
        :key="`empty-${n}`"
        class="slot empty"
        :class="{ next: n === 1 }"
        aria-hidden="true"
      >
        <span class="slot-number">{{ bars.length + n }}</span>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.heading {
  display: flex;
  align-items: baseline;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 0.5rem;
}
.heading h2 {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 800;
}
.progress {
  margin: 0;
  color: var(--muted);
}
.tape {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr));
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.slot {
  display: grid;
  place-items: center;
  min-height: 4.5rem;
  padding: 0.35rem;
  border: 3px solid var(--border);
  border-radius: var(--radius-panel);
  background: var(--surface);
}
.slot.colored {
  border-color: var(--color);
  color: var(--color);
}
/* Bars still to come: dashed and numbered; the next one is darker */
.slot.empty {
  border-style: dashed;
  background: transparent;
  color: var(--muted);
}
.slot.empty.next {
  border-color: var(--ink);
  color: var(--ink);
}
.slot-number {
  font-size: 1.25rem;
  font-weight: 700;
}
.final .tape {
  grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr));
}
.final .slot {
  min-height: 7rem;
}
.slot.filled {
  grid-template-rows: 1fr auto;
  place-items: stretch;
  gap: 0.25rem;
}
.slot-notes {
  min-height: 3.25rem;
}
.final .slot-notes {
  min-height: 5.5rem;
}
.final .heading h2 {
  font-size: 2rem;
}

/* Phones: the tape is one compact row of four slots (eight bars take two rows) */
@media (max-width: 40rem) {
  .heading {
    gap: 0.5rem;
    margin-bottom: 0.3rem;
  }
  .heading h2 {
    font-size: 1.05rem;
  }
  .progress {
    font-size: 0.9rem;
  }
  .tape {
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .slot {
    min-height: 2.75rem;
    padding: 0.2rem;
    border-width: 2px;
  }
  .slot-notes {
    min-height: 1.75rem;
  }
  .slot-number {
    font-size: 1rem;
  }
  .final .tape {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .final .slot {
    min-height: 5rem;
  }
  .final .slot-notes {
    min-height: 3.5rem;
  }
  .final .heading h2 {
    font-size: 1.35rem;
  }
}
</style>
