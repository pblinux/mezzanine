/** Pure MIDI helpers, kept apart from Web MIDI so they can be tested. */

/** Whether a MIDI message starts a note: a note-on with velocity above zero, on any channel. */
export function isNoteOn(data: ArrayLike<number>): boolean {
  return data.length >= 3 && (data[0]! & 0xf0) === 0x90 && data[2]! > 0
}

/**
 * Tells a device echoing back the notes it was sent (MIDI thru) from a person pressing a pad:
 * a note on the same channel and pitch within `windowMs` of one that was sent is an echo. Pads
 * that press should send on a channel the music doesn't use, so a press is never mistaken.
 */
export class EchoFilter {
  private sent: { channel: number, pitch: number, time: number }[] = []

  constructor(private readonly windowMs = 150) {}

  /**
   * A note sent to the device: channel 1–16, and the time it will be played (milliseconds,
   * performance clock).
   */
  noteSent(channel: number, pitch: number, time: number) {
    this.sent.push({ channel, pitch, time })
  }

  isEcho(channel: number, pitch: number, time: number): boolean {
    this.sent = this.sent.filter(s => s.time >= time - this.windowMs)
    return this.sent.some(s => s.channel === channel && s.pitch === pitch && Math.abs(s.time - time) < this.windowMs)
  }
}

/** Channel (1–16) of a channel message. */
export function channelOf(data: ArrayLike<number>): number {
  return (data[0]! & 0x0f) + 1
}

/**
 * The drum sounds the generator plays, with their General MIDI percussion keys (the same as
 * src/generator/drums.py). A device with its own kit gets a note per sound instead: a drum map.
 */
export const DRUM_SOUNDS = {
  kick: 36,
  snare: 38,
  hat: 42,
  crash: 49,
  highTom: 50,
  midTom: 47,
  lowTom: 45,
} as const

export type DrumSound = keyof typeof DRUM_SOUNDS
/** The device note that plays each drum sound. */
export type DrumMap = Record<DrumSound, number>

export const GENERAL_MIDI_DRUMS: DrumMap = { ...DRUM_SOUNDS }

/** The device note for a General MIDI drum key: the mapped one, or the key itself if unmapped. */
export function mapDrumKey(key: number, map: DrumMap): number {
  const sound = (Object.keys(DRUM_SOUNDS) as DrumSound[]).find(s => DRUM_SOUNDS[s] === key)
  return sound ? map[sound] : key
}

/**
 * Where a note lands on a Teenage Engineering EP sampler in its default MIDI mode: notes 36–83
 * play a fixed pad, 12 per group (36–47 group A, 48–59 B, 60–71 C, 72–83 D), whatever the
 * channel and whatever group is open on the device. Pads are labeled like a number pad.
 * Null outside that range.
 */
export const EP_PAD_LABELS = ['.', '0', 'enter', '1', '2', '3', '4', '5', '6', '7', '8', '9'] as const

export function epPad(note: number): { group: string, pad: string } | null {
  if (note < 36 || note > 83) return null
  const index = note - 36
  return { group: 'ABCD'[Math.floor(index / 12)]!, pad: EP_PAD_LABELS[index % 12]! }
}
