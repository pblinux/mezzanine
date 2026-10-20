/** A note or rest, as exchanged with the API. Durations are in grid steps (sixteenth notes). */
export interface NoteEvent {
  pitch: number | null
  duration: number
}

/** An accompaniment chord: one per half-bar. */
export interface Chord {
  name: string
  /** MIDI pitches, bass first. */
  pitches: number[]
}

const NOTE_NAMES = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B']

export function noteName(pitch: number | null): string {
  if (pitch === null) return 'Rest'
  return `${NOTE_NAMES[pitch % 12]}${Math.floor(pitch / 12) - 1}`
}

export function describeEvents(events: NoteEvent[]): string {
  return events.map(e => noteName(e.pitch)).join(', ')
}

export function totalSteps(events: NoteEvent[]): number {
  return events.reduce((sum, e) => sum + e.duration, 0)
}

export function stepSeconds(bpm: number, stepsPerBeat: number): number {
  return 60 / bpm / stepsPerBeat
}
