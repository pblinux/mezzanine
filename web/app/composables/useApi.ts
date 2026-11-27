import { INSTRUMENTS, type Instruments } from '~/utils/instruments'
import type { Chord, DrumHit, NoteEvent } from '~/utils/music'

export interface ApiConfig {
  steps_per_beat: number
  bar_length: number
  min_candidates: number
  max_candidates: number
  scales: Scale[]
  styles: Style[]
  phrase_lengths: number[]
  /** Direct-condition options for each scale. */
  direct_options: Record<Scale, NoteEvent[]>
  /** A public demo: sessions are not recorded. */
  public_demo: boolean
}

export type Scale = 'any' | 'major' | 'pentatonic'
/** The corpus the AI learned from: folk (Nottingham), pop (POP909) or Bach chorales. */
export type Style = 'folk' | 'pop' | 'chorale'

export type Condition = 'ai' | 'direct'
/** What made a press: the keyboard or a click, a held facial gesture, or a note from a MIDI device. */
export type SwitchInput = 'switch' | 'camera' | 'midi'
export type RoundAction = 'select' | 'regenerate' | 'replay' | 'undo' | 'pause' | 'quit'

export interface RoundLog {
  index: number
  options: NoteEvent[][]
  action: RoundAction
  selected?: number | null
  /** Seconds since the options were shown or the last action, excluding pauses. */
  response_time: number
  /** Seconds from the chosen item's highlight to the switch press, when scanned. */
  press_latency?: number | null
  /** What made the press, when scanned. */
  input?: SwitchInput | null
}

/** Typed client for the local FastAPI server. */
export function useApi() {
  const base = useRuntimeConfig().public.apiBase as string
  const api = $fetch.create({ baseURL: base })

  return {
    soundfontUrl: `${base}/soundfont`,
    config: () => api<ApiConfig>('/config'),
    candidates: (history: NoteEvent[], options: { count: number, style: Style, scale: Scale, phraseLength: number }) =>
      api<{ candidates: NoteEvent[][], chords: Chord[][], drums: DrumHit[][] }>('/candidates', {
        method: 'POST',
        body: {
          history,
          count: options.count,
          style: options.style,
          scale: options.scale,
          phrase_length: options.phraseLength,
        },
      }),
    /** The phrase as a file to keep: MIDI, or audio rendered with the app's SoundFont. */
    exportPhrase: (
      events: NoteEvent[],
      options: { bpm: number, style: Style, accompaniment: boolean, drums: boolean, phraseLength: number, instruments: Instruments },
      format: 'midi' | 'wav',
    ) =>
      api<Blob>('/export', {
        method: 'POST',
        body: {
          events,
          bpm: options.bpm,
          style: options.style,
          accompaniment: options.accompaniment,
          drums: options.drums,
          phrase_length: options.phraseLength,
          melody_program: INSTRUMENTS[options.instruments.melody],
          chord_program: INSTRUMENTS[options.instruments.chords],
          format,
        },
        responseType: 'blob',
      }),
    /** Drums for a whole phrase, steps from its start. */
    drums: (events: NoteEvent[], phraseLength: number) =>
      api<{ hits: DrumHit[] }>('/drums', { method: 'POST', body: { events, phrase_length: phraseLength } })
        .then(r => r.hits),
    /** Chords for a whole phrase, one per complete half-bar. */
    harmonize: (events: NoteEvent[], style: Style) =>
      api<{ chords: Chord[] }>('/harmonize', { method: 'POST', body: { events, style } }).then(r => r.chords),
    startSession: (participant: string, condition: Condition, config: Record<string, unknown>) =>
      api<{ session_id: string }>('/sessions', { method: 'POST', body: { participant, condition, config } })
        .then(r => r.session_id),
    logRound: (sessionId: string, round: RoundLog) =>
      api(`/sessions/${sessionId}/rounds`, { method: 'POST', body: round }),
    endSession: (sessionId: string, phrase: NoteEvent[]) =>
      api(`/sessions/${sessionId}/end`, { method: 'POST', body: { phrase } }),
  }
}

/** Server configuration, fetched once on the setup page and shared across pages. */
export function useServerConfig() {
  return useState<ApiConfig | null>('server-config', () => null)
}
