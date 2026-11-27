import { WorkletSynthesizer } from 'spessasynth_lib'
import processorUrl from 'spessasynth_lib/dist/spessasynth_processor.min.js?url'
import { INSTRUMENTS, type Instruments } from '~/utils/instruments'
import { GENERAL_MIDI_DRUMS, mapDrumKey, type DrumMap } from '~/utils/midi'
import type { Chord, DrumHit, NoteEvent } from '~/utils/music'

const CHANNEL = 0
const VELOCITY = 100
// Accompaniment on its own channel, soft so the melody stays in front
const CHORD_CHANNEL = 1
const CHORD_VELOCITY = 45
const DRUM_CHANNEL = 9 // General MIDI percussion

// The synth can't cancel notes scheduled ahead, so notes are handed to it only shortly before
// they sound; stopping drops the rest
const LOOKAHEAD_SECONDS = 0.06
const PUMP_MS = 20

interface NoteMessage {
  time: number
  on: boolean
  channel: number
  pitch: number
  velocity: number
}

// One audio engine for the whole app
let context: AudioContext | null = null
let synth: WorkletSynthesizer | null = null
let loading: Promise<void> | null = null
let pending: { timer: ReturnType<typeof setTimeout>, resolve: () => void } | null = null
let queue: NoteMessage[] = []
let sentAhead: NoteMessage[] = [] // note-ons handed to the synth that haven't started yet
let pump: ReturnType<typeof setInterval> | undefined

/** Where each part plays: a MIDI channel (1–16) on a device, or 0 for this computer. */
export interface MidiChannels {
  melody: number
  chords: number
  drums: number
}

// Optional MIDI output: parts with a channel play on the device instead of the SoundFont
let midiOutput: MIDIOutput | null = null
let midiChannelOf: Record<number, number> = {} // synth channel -> MIDI channel (1–16)
let midiDrumMap: DrumMap = GENERAL_MIDI_DRUMS // which device note plays each drum sound
const midiSounding = new Map<string, NoteMessage>() // MIDI notes started and not yet released

function sendMidi(message: NoteMessage, channel: number) {
  // Drum hits play the device's own kit: each sound goes to the note it was mapped to
  if (message.channel === DRUM_CHANNEL) message = { ...message, pitch: mapDrumKey(message.pitch, midiDrumMap) }
  // Web Audio and Web MIDI use different clocks: convert the audio time to performance time
  const at = performance.now() + (message.time - context!.currentTime) * 1000
  const status = (message.on ? 0x90 : 0x80) | (channel - 1)
  midiOutput!.send([status, message.pitch, message.on ? message.velocity : 0], at)
  const key = `${channel}:${message.pitch}`
  if (message.on) {
    midiSounding.set(key, message)
    noteSentToMidi(channel, message.pitch, at)
  }
  else {
    midiSounding.delete(key)
  }
}

function send(message: NoteMessage) {
  const midiChannel = midiOutput ? midiChannelOf[message.channel] : undefined
  if (midiChannel) sendMidi(message, midiChannel)
  else if (message.on) synth!.noteOn(message.channel, message.pitch, message.velocity, { time: message.time })
  else synth!.noteOff(message.channel, message.pitch, { time: message.time })
}

/** Release every MIDI note still sounding or about to start, now. */
function silenceMidi() {
  if (!midiOutput) return
  // Drop scheduled messages where the browser supports it (in the spec, not in every browser yet)
  const output = midiOutput as MIDIOutput & { clear?: () => void }
  output.clear?.()
  for (const [key, message] of midiSounding) {
    const channel = Number(key.split(':')[0])
    // A note-on scheduled a few milliseconds ahead may still go out: release it just after
    const at = Math.max(performance.now(), performance.now() + (message.time - context!.currentTime) * 1000 + 1)
    midiOutput.send([0x80 | (channel - 1), message.pitch, 0], at)
  }
  midiSounding.clear()
  for (const channel of new Set(Object.values(midiChannelOf).filter(c => c > 0))) {
    midiOutput.send([0xb0 | (channel - 1), 123, 0]) // all notes off
  }
}

function pumpQueue() {
  const now = context!.currentTime
  while (queue.length && queue[0]!.time < now + LOOKAHEAD_SECONDS) {
    const message = queue.shift()!
    send(message)
    if (message.on) sentAhead.push(message)
  }
  sentAhead = sentAhead.filter(m => m.time > now)
  if (!queue.length) {
    clearInterval(pump)
    pump = undefined
  }
}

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
      setInstruments({ melody: 'piano', chords: 'strings' })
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
    clearInterval(pump)
    pump = undefined
    queue = []
    // Notes already handed over but not started: release them at the instant they would start
    for (const m of sentAhead) {
      if (!(midiOutput && midiChannelOf[m.channel])) synth?.noteOff(m.channel, m.pitch, { time: m.time })
    }
    sentAhead = []
    synth?.stopAll(true)
    silenceMidi()
    if (pending) {
      clearTimeout(pending.timer)
      pending.resolve()
      pending = null
    }
  }

  /**
   * Play events back to back, optionally over chords (one every stepsPerChord grid steps) and
   * drums (steps from the start); resolves when the last event ends (or when stopped).
   */
  function play(
    events: NoteEvent[],
    secondsPerStep: number,
    { chords = [], stepsPerChord = 8, drums = [] }: { chords?: Chord[], stepsPerChord?: number, drums?: DrumHit[] } = {},
  ): Promise<void> {
    stop()
    if (!context || !synth) return Promise.resolve()
    const start = context.currentTime + 0.05
    const messages: NoteMessage[] = []
    chords.forEach((chord, i) => {
      const on = start + i * stepsPerChord * secondsPerStep
      const off = on + stepsPerChord * secondsPerStep - 0.03
      for (const pitch of chord.pitches) {
        messages.push({ time: on, on: true, channel: CHORD_CHANNEL, pitch, velocity: CHORD_VELOCITY })
        messages.push({ time: off, on: false, channel: CHORD_CHANNEL, pitch, velocity: 0 })
      }
    })
    for (const hit of drums) {
      const on = start + hit.step * secondsPerStep
      messages.push({ time: on, on: true, channel: DRUM_CHANNEL, pitch: hit.key, velocity: hit.velocity })
      messages.push({ time: on + secondsPerStep, on: false, channel: DRUM_CHANNEL, pitch: hit.key, velocity: 0 })
    }
    let time = start
    for (const event of events) {
      const end = time + event.duration * secondsPerStep
      if (event.pitch !== null) {
        messages.push({ time, on: true, channel: CHANNEL, pitch: event.pitch, velocity: VELOCITY })
        // Release slightly early so repeated notes are heard as separate attacks
        messages.push({ time: end - 0.02, on: false, channel: CHANNEL, pitch: event.pitch, velocity: 0 })
      }
      time = end
    }
    queue = messages.sort((a, b) => a.time - b.time)
    pumpQueue()
    if (queue.length) pump = setInterval(pumpQueue, PUMP_MS)
    const durationMs = (time - context.currentTime) * 1000
    return new Promise((resolve) => {
      pending = { timer: setTimeout(() => { pending = null; resolve() }, durationMs), resolve }
    })
  }

  /** The SoundFont instruments for the melody and the chords (a MIDI device keeps its own sounds). */
  function setInstruments(instruments: Instruments) {
    synth?.programChange(CHANNEL, INSTRUMENTS[instruments.melody])
    synth?.programChange(CHORD_CHANNEL, INSTRUMENTS[instruments.chords])
  }

  /**
   * Play the music's parts on a MIDI device: each part with a channel goes to it, the rest stay
   * on this computer, and drum sounds go to the notes of the drum map. Scanning cues always
   * sound here. Pass null to play everything here.
   */
  function routeToMidi(output: MIDIOutput | null, channels?: MidiChannels, drumMap: DrumMap = GENERAL_MIDI_DRUMS) {
    stop()
    midiOutput = output
    midiDrumMap = drumMap
    midiChannelOf = output && channels
      ? { [CHANNEL]: channels.melody, [CHORD_CHANNEL]: channels.chords, [DRUM_CHANNEL]: channels.drums }
      : {}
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

  return { ready, load, unlock, play, stop, cue, routeToMidi, setInstruments }
}
