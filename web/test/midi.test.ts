import { describe, expect, it } from 'vitest'
import { channelOf, DRUM_SOUNDS, EchoFilter, epPad, GENERAL_MIDI_DRUMS, isNoteOn, mapDrumKey } from '../app/utils/midi'

describe('isNoteOn', () => {
  it('accepts note-ons on any channel', () => {
    expect(isNoteOn([0x90, 60, 100])).toBe(true)
    expect(isNoteOn([0x99, 36, 1])).toBe(true)
  })

  it('ignores note-offs, zero-velocity note-ons and other messages', () => {
    expect(isNoteOn([0x80, 60, 64])).toBe(false)
    expect(isNoteOn([0x90, 60, 0])).toBe(false) // a common way to send note-off
    expect(isNoteOn([0xb0, 123, 0])).toBe(false)
    expect(isNoteOn([0xf8])).toBe(false) // clock
  })
})

describe('channelOf', () => {
  it('reads the channel, 1 to 16', () => {
    expect(channelOf([0x90, 60, 100])).toBe(1)
    expect(channelOf([0x89, 36, 0])).toBe(10)
  })
})

describe('EchoFilter', () => {
  it('treats the same channel and pitch near a sent note as an echo', () => {
    const filter = new EchoFilter(150)
    filter.noteSent(1, 60, 1000)
    expect(filter.isEcho(1, 60, 1010)).toBe(true)
  })

  it('lets other pitches, other channels and later presses through', () => {
    const filter = new EchoFilter(150)
    filter.noteSent(1, 60, 1000)
    expect(filter.isEcho(1, 62, 1010)).toBe(false)
    expect(filter.isEcho(10, 60, 1010)).toBe(false) // a pad on its own channel, same note as the music
    expect(filter.isEcho(1, 60, 1300)).toBe(false)
  })

  it('handles notes sent ahead of time', () => {
    const filter = new EchoFilter(150)
    filter.noteSent(2, 64, 2000) // scheduled for later
    expect(filter.isEcho(2, 64, 1950)).toBe(true)
    expect(filter.isEcho(2, 64, 1700)).toBe(false)
  })
})

describe('mapDrumKey', () => {
  it('sends each drum sound to the note it was mapped to', () => {
    const map = { ...GENERAL_MIDI_DRUMS, kick: 40, snare: 41 }
    expect(mapDrumKey(DRUM_SOUNDS.kick, map)).toBe(40)
    expect(mapDrumKey(DRUM_SOUNDS.snare, map)).toBe(41)
    expect(mapDrumKey(DRUM_SOUNDS.hat, map)).toBe(42) // unchanged
    expect(mapDrumKey(99, map)).toBe(99) // not a generated drum sound
  })
})

describe('epPad', () => {
  it('finds the group and pad an EP sampler plays for a note', () => {
    expect(epPad(36)).toEqual({ group: 'A', pad: '.' })
    expect(epPad(39)).toEqual({ group: 'A', pad: '1' })
    expect(epPad(48)).toEqual({ group: 'B', pad: '.' })
    expect(epPad(83)).toEqual({ group: 'D', pad: '9' })
    expect(epPad(35)).toBeNull()
    expect(epPad(84)).toBeNull()
  })
})
