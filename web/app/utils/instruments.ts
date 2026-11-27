/** Instruments of the General MIDI SoundFont offered for the melody and the chords. */
import type { Style } from '~/composables/useApi'

/** General MIDI program numbers (0-based), by the key of their translated name. */
export const INSTRUMENTS = {
  piano: 0,
  electricPiano: 4,
  harpsichord: 6,
  vibraphone: 11,
  marimba: 12,
  organ: 16,
  churchOrgan: 19,
  nylonGuitar: 24,
  violin: 40,
  harp: 46,
  strings: 48,
  choir: 52,
  trumpet: 56,
  clarinet: 71,
  flute: 73,
  synthLead: 80,
  warmPad: 89,
  kalimba: 108,
  steelDrums: 114,
} as const

export type Instrument = keyof typeof INSTRUMENTS

export interface Instruments {
  melody: Instrument
  chords: Instrument
}

/** What each style sounds like unless the facilitator chooses otherwise. */
export const STYLE_INSTRUMENTS: Record<Style, Instruments> = {
  folk: { melody: 'violin', chords: 'nylonGuitar' }, // the Nottingham tunes are fiddle tunes
  pop: { melody: 'electricPiano', chords: 'warmPad' },
  chorale: { melody: 'churchOrgan', chords: 'choir' },
}

/** The instruments to play: the chosen ones, or the style's where none was chosen. */
export function instrumentsFor(style: Style, chosen: { melody: Instrument | null, chords: Instrument | null }): Instruments {
  const defaults = STYLE_INSTRUMENTS[style]
  return { melody: chosen.melody ?? defaults.melody, chords: chosen.chords ?? defaults.chords }
}
