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

export function totalSteps(events: NoteEvent[]): number {
  return events.reduce((sum, e) => sum + e.duration, 0)
}

export function stepSeconds(bpm: number, stepsPerBeat: number): number {
  return 60 / bpm / stepsPerBeat
}
