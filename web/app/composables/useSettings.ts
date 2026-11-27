import type { Condition, Scale, Style } from './useApi'
import type { MidiChannels } from './useAudio'
import type { Instrument } from '~/utils/instruments'
import { GENERAL_MIDI_DRUMS, type DrumMap } from '~/utils/midi'
import type { Calibration } from '~/utils/calibration'
import { DEFAULT_HOLD_MS, type CameraCalibration, type Gesture } from '~/utils/gesture'

export type Locale = 'en' | 'es'

export interface Settings {
  /** Language of the interface and the voice. */
  locale: Locale
  participant: string
  condition: Condition
  /** Time each item stays highlighted, in milliseconds. */
  scanMs: number
  /** Presses closer than this to the previous one are ignored, in milliseconds. */
  ignoreRepeatMs: number
  /** Full passes over a group's items before scanning returns to the groups. */
  itemLoops: number
  candidates: number
  /** What the AI learned from; doesn't change the notes available. */
  style: Style
  /** Notes both conditions may use. */
  scale: Scale
  /** Bars per phrase: the generator aims its cadence at the last one. */
  phraseLength: number
  bpm: number
  /** Instrument of the melody; null for the style's. */
  melodyInstrument: Instrument | null
  /** Instrument of the chords; null for the style's. */
  chordInstrument: Instrument | null
  /** Play chords under the melody. */
  accompaniment: boolean
  /** Play drums under the melody (off by default: extra sound can overwhelm some people). */
  drums: boolean
  voice: boolean
  /** How the scanned item lights up: filled with its own color, or black and yellow. */
  highlightStyle: 'pad' | 'neutral'
  /** Latest reaction-time calibration; only valid for the participant it was measured with. */
  calibration: Calibration | null
  /** A facial gesture read by the camera also works as the switch. */
  cameraEnabled: boolean
  cameraGesture: Gesture
  /** How long the gesture must be held to count, in milliseconds. */
  cameraHoldMs: number
  /** Only valid for the participant and gesture it was measured with. */
  cameraCalibration: CameraCalibration | null
  /** Show the camera image next to the gesture meter during the session. */
  cameraPreview: boolean
  /** A note from a MIDI device (a pad or a key) also works as the switch. */
  midiInput: boolean
  /** The MIDI input whose notes press; empty for any. */
  midiInputId: string
  /** The MIDI output that plays the music; empty to play it on this computer. */
  midiOutputId: string
  /** MIDI channel of each part on that output; 0 keeps the part on this computer. */
  midiChannels: MidiChannels
  /** The note that plays each drum sound on the MIDI output (General MIDI by default). */
  midiDrumMap: DrumMap
}

function browserLocale(): Locale {
  return import.meta.client && navigator.language.toLowerCase().startsWith('es') ? 'es' : 'en'
}

export const DEFAULT_SETTINGS: Settings = {
  locale: browserLocale(),
  participant: '',
  condition: 'ai',
  scanMs: 1500,
  ignoreRepeatMs: 300,
  itemLoops: 2,
  candidates: 3,
  style: 'folk',
  scale: 'any',
  phraseLength: 4,
  bpm: 100,
  melodyInstrument: null,
  chordInstrument: null,
  accompaniment: true,
  drums: false,
  voice: true,
  highlightStyle: 'pad',
  calibration: null,
  cameraEnabled: false,
  cameraGesture: 'mouth',
  cameraHoldMs: DEFAULT_HOLD_MS,
  cameraCalibration: null,
  cameraPreview: true,
  midiInput: false,
  midiInputId: '',
  midiOutputId: '',
  // A sampler or drum machine plays the drums; melody and chords need a pitched sound, so they
  // stay on this computer unless the facilitator sends them to a channel
  midiChannels: { melody: 0, chords: 0, drums: 1 },
  midiDrumMap: { ...GENERAL_MIDI_DRUMS },
}

const STORAGE_KEY = 'mezzanine.settings'

function readStored(): Partial<Settings> {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')
  }
  catch {
    return {}
  }
}

/**
 * Session settings, remembered in this browser so every session on the same machine starts
 * from the same configuration.
 */
export function useSettings() {
  const settings = useState<Settings>('settings', () => ({ ...DEFAULT_SETTINGS, ...readStored() }))

  function save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings.value))
    }
    catch {
      // Storage can be unavailable (private mode); settings still work for this visit
    }
  }

  return { settings, save }
}
