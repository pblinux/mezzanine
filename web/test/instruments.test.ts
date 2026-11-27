import { describe, expect, it } from 'vitest'
import { INSTRUMENTS, instrumentsFor, STYLE_INSTRUMENTS } from '../app/utils/instruments'

describe('instrumentsFor', () => {
  it("uses the style's instruments unless others are chosen", () => {
    expect(instrumentsFor('folk', { melody: null, chords: null })).toEqual(STYLE_INSTRUMENTS.folk)
    expect(instrumentsFor('pop', { melody: 'flute', chords: null })).toEqual({ melody: 'flute', chords: STYLE_INSTRUMENTS.pop.chords })
  })

  it('only offers valid General MIDI programs', () => {
    for (const program of Object.values(INSTRUMENTS)) expect(program).toBeGreaterThanOrEqual(0)
    for (const program of Object.values(INSTRUMENTS)) expect(program).toBeLessThanOrEqual(127)
    for (const { melody, chords } of Object.values(STYLE_INSTRUMENTS)) expect([melody, chords].every(i => i in INSTRUMENTS)).toBe(true)
  })
})
