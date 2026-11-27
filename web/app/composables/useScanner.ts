import type { Ref } from 'vue'
import type { Settings } from './useSettings'
import type { SwitchInput } from './useApi'

export interface ScanItem {
  id: string
  /** Announced to screen readers, and spoken when voice is on and the item has no sound of its own. */
  label: string
  /** Called when the item is highlighted, e.g. to play its music. */
  onHighlight?: () => void
  /** Minimum time the item stays highlighted, in milliseconds (e.g. to hear a whole bar). */
  minMs?: number
}

export interface ScanGroup {
  id: string
  label: string
  items: ScanItem[]
}

/** A press of the switch and what happened to it, for feedback. */
export interface PressRecord {
  input: SwitchInput
  /** Which key, or the MIDI note; empty when there is nothing more to say. */
  detail: string
  /** Ignored presses say why: too soon after the previous one, or while a choice is handled. */
  ignored: 'tooSoon' | 'busy' | null
  /** Milliseconds since the previous accepted press, when ignored as too soon. */
  sinceMs: number | null
}

interface ScannerOptions {
  groups: Ref<ScanGroup[]>
  settings: Ref<Settings>
  /** pressLatency: seconds from the item's highlight to the press. */
  onSelect: (group: ScanGroup, item: ScanItem, pressLatency: number) => void | Promise<void>
}

/**
 * Single-switch group-item scanning.
 *
 * The highlight steps through the groups; a press enters the highlighted group and the
 * highlight steps through its items; a second press selects the item. After `itemLoops`
 * passes without a press, scanning returns to the groups. The order never changes, and
 * after every selection scanning restarts from the first group.
 */
export function useScanner({ groups, settings, onSelect }: ScannerOptions) {
  const audio = useAudio()
  const speech = useSpeech()

  const running = ref(false)
  const paused = ref(false)
  const busy = ref(false) // a selection is being handled
  const level = ref<'group' | 'item'>('group')
  const groupIndex = ref(0)
  const itemIndex = ref(0)
  let loops = 0
  let lastPressTime = -Infinity
  const lastInput = ref<SwitchInput>('switch')
  const lastPress = ref<PressRecord | null>(null)
  const pressCount = ref(0)
  const ignoredCount = ref(0)
  let highlightedAt = 0
  let timer: ReturnType<typeof setTimeout> | undefined

  const group = computed(() => groups.value[groupIndex.value])
  const item = computed(() => (level.value === 'item' ? group.value?.items[itemIndex.value] : undefined))
  const highlightedId = computed(() => (level.value === 'group' ? group.value?.id : item.value?.id))
  const currentLabel = computed(() => (level.value === 'group' ? group.value?.label : item.value?.label) ?? '')

  function clearFeedback() {
    clearTimeout(timer)
    audio.stop()
    speech.cancel()
  }

  /** Give feedback for the highlighted group or item and schedule the next step. */
  function show() {
    clearFeedback()
    if (!running.value || paused.value || !group.value) return
    highlightedAt = performance.now()
    audio.cue('step')
    let duration = settings.value.scanMs
    if (level.value === 'group') {
      if (settings.value.voice) speech.speak(group.value.label)
    }
    else if (item.value) {
      if (item.value.onHighlight) item.value.onHighlight()
      else if (settings.value.voice) speech.speak(item.value.label)
      duration = Math.max(duration, item.value.minMs ?? 0)
    }
    timer = setTimeout(advance, duration)
  }

  function advance() {
    if (level.value === 'group') {
      groupIndex.value = (groupIndex.value + 1) % groups.value.length
    }
    else if (++itemIndex.value >= (group.value?.items.length ?? 0)) {
      itemIndex.value = 0
      if (++loops >= settings.value.itemLoops) level.value = 'group'
    }
    show()
  }

  function restart() {
    level.value = 'group'
    groupIndex.value = 0
    itemIndex.value = 0
    show()
  }

  function start() {
    running.value = true
    paused.value = false
    restart()
  }

  function stop() {
    running.value = false
    clearFeedback()
  }

  function pause() {
    paused.value = true
    clearFeedback()
  }

  /**
   * The switch, whether a key, a click, a camera gesture or a MIDI note. Presses too close to
   * the previous one are ignored (e.g. tremor, bounce), whatever made them.
   */
  async function press(input: SwitchInput = 'switch', detail = '') {
    const now = performance.now()
    if (now - lastPressTime < settings.value.ignoreRepeatMs) {
      record(input, detail, 'tooSoon', Math.round(now - lastPressTime))
      return
    }
    lastPressTime = now
    lastInput.value = input
    if (!running.value) return
    if (busy.value) {
      record(input, detail, 'busy', null)
      return
    }
    record(input, detail, null, null)

    if (paused.value) {
      paused.value = false
      restart()
    }
    else if (level.value === 'group') {
      level.value = 'item'
      itemIndex.value = 0
      loops = 0
      show()
    }
    else if (group.value && item.value) {
      const pressLatency = Math.round(now - highlightedAt) / 1000
      clearFeedback()
      audio.cue('select')
      busy.value = true
      try {
        await onSelect(group.value, item.value, pressLatency)
      }
      finally {
        busy.value = false
      }
      if (running.value && !paused.value) restart()
    }
  }

  function record(input: SwitchInput, detail: string, ignored: PressRecord['ignored'], sinceMs: number | null) {
    lastPress.value = { input, detail, ignored, sinceMs }
    pressCount.value++
    if (ignored) ignoredCount.value++
  }

  onBeforeUnmount(stop)

  return { running, paused, busy, level, highlightedId, currentLabel, lastInput, lastPress, pressCount, ignoredCount, start, stop, pause, press }
}
