import type { NoteEvent } from '~/utils/music'

/** Note names in the interface language (C D E… or Do Re Mi…). */
export function useMusicText() {
  const { t } = useI18n()

  function noteName(pitch: number) {
    return t(`notes.names.${pitch % 12}`)
  }

  /** A note for an option label: octave 4 (around middle C) is plain, others say high or low. */
  function noteLabel(pitch: number | null) {
    if (pitch === null) return t('notes.rest')
    const octave = Math.floor(pitch / 12) - 1
    if (octave > 4) return t('notes.high', { note: noteName(pitch) })
    if (octave < 4) return t('notes.low', { note: noteName(pitch) })
    return noteName(pitch)
  }

  /** Spoken or screen-reader description of a group of notes. */
  function describe(events: NoteEvent[]) {
    return events.map(e => (e.pitch === null ? t('notes.rest') : noteName(e.pitch))).join(', ')
  }

  function seconds(ms: number) {
    return t('notes.seconds', { value: (ms / 1000).toFixed(1) })
  }

  return { noteLabel, describe, seconds }
}
