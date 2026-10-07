<script setup lang="ts">
import { totalSteps, type NoteEvent } from '~/utils/music'

const props = defineProps<{
  events: NoteEvent[]
  /** Width of the view in grid steps; defaults to the events' total length. */
  steps?: number
}>()

// Pitch range drawn (A3–D6): covers almost all of the transposed corpus, rarer notes are clamped
const LOW = 57
const HIGH = 86
const STEP_WIDTH = 10
const HEIGHT = 100

const notes = computed(() => {
  let start = 0
  return props.events.map((event) => {
    const note = { ...event, start }
    start += event.duration
    return note
  })
})
const width = computed(() => (props.steps ?? totalSteps(props.events)) * STEP_WIDTH)

function y(pitch: number) {
  const clamped = Math.min(HIGH, Math.max(LOW, pitch))
  return ((HIGH - clamped) / (HIGH - LOW)) * (HEIGHT - 10)
}
</script>

<template>
  <!-- Decorative: the parent provides the text alternative -->
  <svg
    class="bar-view"
    :viewBox="`0 0 ${width} ${HEIGHT}`"
    preserveAspectRatio="none"
    aria-hidden="true"
  >
    <line
      v-for="beat in Math.floor(width / (STEP_WIDTH * 4))"
      :key="beat"
      class="beat-line"
      :x1="beat * STEP_WIDTH * 4"
      :x2="beat * STEP_WIDTH * 4"
      y1="0"
      :y2="HEIGHT"
    />
    <template v-for="note in notes" :key="note.start">
      <rect
        v-if="note.pitch !== null"
        class="note"
        :x="note.start * STEP_WIDTH + 1"
        :y="y(note.pitch)"
        :width="note.duration * STEP_WIDTH - 2"
        height="10"
        rx="2"
      />
      <line
        v-else
        class="rest"
        :x1="note.start * STEP_WIDTH + 3"
        :x2="(note.start + note.duration) * STEP_WIDTH - 3"
        :y1="HEIGHT / 2"
        :y2="HEIGHT / 2"
      />
    </template>
  </svg>
</template>

<style scoped>
.bar-view {
  display: block;
  width: 100%;
  height: 100%;
}
.note {
  fill: currentColor;
}
.rest {
  stroke: currentColor;
  stroke-width: 3;
  stroke-dasharray: 6 4;
}
.beat-line {
  stroke: currentColor;
  stroke-opacity: 0.25;
  stroke-width: 1;
  vector-effect: non-scaling-stroke;
}
</style>
