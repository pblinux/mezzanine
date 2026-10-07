import { WorkletSynthesizer } from 'spessasynth_lib'
import processorUrl from 'spessasynth_lib/dist/spessasynth_processor.min.js?url'
import type { NoteEvent } from '~/utils/music'

const CHANNEL = 0
const VELOCITY = 100
const PIANO = 0 // General MIDI program

// One audio engine for the whole app
let context: AudioContext | null = null
let synth: WorkletSynthesizer | null = null
let loading: Promise<void> | null = null
let pending: { timer: ReturnType<typeof setTimeout>, resolve: () => void } | null = null

/**
 * Browser audio: the same General MIDI SoundFont as the Python synth, plus short
 * synthesized cues (earcons) for scanning feedback.
 */
export function useAudio() {
  const ready = useState('audio-ready', () => false)

  /** Load the SoundFont. Safe to call repeatedly. */
  function load(soundfontUrl: string): Promise<void> {
    loading ??= (async () => {
      context = new AudioContext()
      await context.audioWorklet.addModule(processorUrl)
      synth = new WorkletSynthesizer(context)
      synth.connect(context.destination)
      const soundfont = await (await fetch(soundfontUrl)).arrayBuffer()
      await synth.soundBankManager.addSoundBank(soundfont, 'main')
      await synth.isReady
      synth.programChange(CHANNEL, PIANO)
      ready.value = true
    })().catch((error) => {
      loading = null
      throw error
    })
    return loading
  }

  /** Browsers only allow audio after a user gesture: call this from one. */
  async function unlock() {
    await context?.resume()
  }

  /** Stop any music still sounding or scheduled. */
  function stop() {
    synth?.stopAll(true)
    if (pending) {
      clearTimeout(pending.timer)
      pending.resolve()
      pending = null
    }
  }

  /** Play events back to back; resolves when the last one ends (or when stopped). */
  function play(events: NoteEvent[], secondsPerStep: number): Promise<void> {
    stop()
    if (!context || !synth) return Promise.resolve()
    let time = context.currentTime + 0.05
    for (const event of events) {
      const end = time + event.duration * secondsPerStep
      if (event.pitch !== null) {
        synth.noteOn(CHANNEL, event.pitch, VELOCITY, { time })
        // Release slightly early so repeated notes are heard as separate attacks
        synth.noteOff(CHANNEL, event.pitch, { time: end - 0.02 })
      }
      time = end
    }
    const durationMs = (time - context.currentTime) * 1000
    return new Promise((resolve) => {
      pending = { timer: setTimeout(() => { pending = null; resolve() }, durationMs), resolve }
    })
  }

  /** Short tones, independent from the music: a tick per scanning step, a chord on selection. */
  function cue(kind: 'step' | 'select') {
    if (!context) return
    const tones = kind === 'step' ? [1320] : [880, 1108.73, 1318.51]
    const length = kind === 'step' ? 0.04 : 0.18
    const start = context.currentTime
    for (const frequency of tones) {
      const oscillator = new OscillatorNode(context, { type: 'sine', frequency })
      const gain = new GainNode(context, { gain: 0 })
      gain.gain.linearRampToValueAtTime(0.15 / tones.length, start + 0.005)
      gain.gain.linearRampToValueAtTime(0, start + length)
      oscillator.connect(gain).connect(context.destination)
      oscillator.start(start)
      oscillator.stop(start + length)
    }
  }

  return { ready, load, unlock, play, stop, cue }
}
