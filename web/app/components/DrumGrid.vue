<script setup lang="ts">
// The drums of one bar on a step grid. Each sound has its own shape, so it never relies on color:
// cymbals on top (hi-hat a short stroke, crash an X), snare a circle and toms a diamond in the
// middle, kick a filled square at the bottom, like a drum machine's rows
import { DRUM_SOUNDS } from '~/utils/midi'
import type { DrumHit } from '~/utils/music'

const props = defineProps<{
  hits: DrumHit[]
  /** Steps in the bar (sixteenth notes). */
  steps: number
}>()

const STEP = 10
const ROW = 12
const TOMS: number[] = [DRUM_SOUNDS.highTom, DRUM_SOUNDS.midTom, DRUM_SOUNDS.lowTom]

const shapes = computed(() => props.hits.map((hit, i) => {
  const x = hit.step * STEP + STEP / 2
  if (hit.key === DRUM_SOUNDS.kick) return { i, kind: 'kick', x, y: ROW * 2.5 }
  if (hit.key === DRUM_SOUNDS.snare) return { i, kind: 'snare', x, y: ROW * 1.5 }
  if (TOMS.includes(hit.key)) return { i, kind: 'tom', x, y: ROW * 1.5 }
  if (hit.key === DRUM_SOUNDS.crash) return { i, kind: 'crash', x, y: ROW / 2 }
  return { i, kind: 'hat', x, y: ROW / 2 }
}))
</script>

<template>
  <!-- Decorative: the drums accompany; what the person chooses is the melody -->
  <svg class="drum-grid" :viewBox="`0 0 ${steps * STEP} ${ROW * 3}`" aria-hidden="true">
    <line
      v-for="beat in Math.floor(steps / 4) - 1"
      :key="beat"
      class="beat-line"
      :x1="beat * STEP * 4"
      :x2="beat * STEP * 4"
      y1="0"
      :y2="ROW * 3"
    />
    <template v-for="shape in shapes" :key="shape.i">
      <rect v-if="shape.kind === 'kick'" :x="shape.x - 4" :y="shape.y - 4" width="8" height="8" class="fill" />
      <circle v-else-if="shape.kind === 'snare'" :cx="shape.x" :cy="shape.y" r="4" class="fill" />
      <path v-else-if="shape.kind === 'tom'" :d="`M ${shape.x} ${shape.y - 5} l 5 5 l -5 5 l -5 -5 z`" class="fill" />
      <path v-else-if="shape.kind === 'crash'" :d="`M ${shape.x - 4} ${shape.y - 4} l 8 8 m 0 -8 l -8 8`" class="stroke" />
      <line v-else :x1="shape.x" :x2="shape.x" :y1="shape.y - 4" :y2="shape.y + 4" class="stroke" />
    </template>
  </svg>
</template>

<style scoped>
.drum-grid {
  display: block;
  width: 100%;
  height: auto;
}
.fill {
  fill: currentColor;
}
.stroke {
  stroke: currentColor;
  stroke-width: 2.5;
  stroke-linecap: round;
}
.beat-line {
  stroke: currentColor;
  stroke-opacity: 0.25;
  stroke-width: 1;
  vector-effect: non-scaling-stroke;
}
</style>
