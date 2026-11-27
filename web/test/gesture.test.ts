import { describe, expect, it } from 'vitest'
import { calibrateGesture, GestureTrigger, gestureScore, releaseLevel } from '../app/utils/gesture'
import { percentile, suggestScanMs } from '../app/utils/calibration'

/** Feed scores at 30 frames per second; return the frame times (ms) at which presses fired. */
function run(trigger: GestureTrigger, scores: number[]): number[] {
  const fired: number[] = []
  scores.forEach((score, i) => {
    const time = Math.round(i * 1000 / 30)
    if (trigger.update(score, time)) fired.push(time)
  })
  return fired
}
const frames = (score: number, ms: number) => Array(Math.round(ms * 30 / 1000)).fill(score)

describe('GestureTrigger', () => {
  it('fires once when the gesture is held long enough', () => {
    const fired = run(new GestureTrigger(0.5, 400), [...frames(0.1, 500), ...frames(0.8, 1500), ...frames(0.1, 500)])
    expect(fired).toHaveLength(1)
    expect(fired[0]! - 500).toBeGreaterThanOrEqual(400)
  })

  it('ignores twitches and natural blinks shorter than the hold time', () => {
    const blinks = Array.from({ length: 10 }, () => [...frames(0.9, 150), ...frames(0.05, 600)]).flat()
    expect(run(new GestureTrigger(0.5, 400), blinks)).toHaveLength(0)
  })

  it('needs the face to relax before the next press', () => {
    // Hovering just under the threshold isn't relaxed enough to re-arm
    const hover = [...frames(0.8, 600), ...frames(0.45, 400), ...frames(0.8, 600)]
    expect(run(new GestureTrigger(0.5, 400), hover)).toHaveLength(1)
    const relax = [...frames(0.8, 600), ...frames(0.1, 400), ...frames(0.8, 600)]
    expect(run(new GestureTrigger(0.5, 400), relax)).toHaveLength(2)
  })

  it('re-arms for a face whose relaxed score is high, with the calibrated release level', () => {
    // A relaxed face at 0.35 (e.g. eyebrows) and a gesture at 0.8: the threshold is 0.575, and
    // 60% of it (0.345) sits below the relaxed face, so the face could never relax enough
    const calibration = calibrateGesture(Array(50).fill(0.35), Array(50).fill(0.8))!
    const presses = [...frames(0.8, 600), ...frames(0.35, 400), ...frames(0.8, 600), ...frames(0.35, 400), ...frames(0.8, 600)]
    expect(run(new GestureTrigger(calibration.threshold, 400), presses)).toHaveLength(1)
    expect(run(new GestureTrigger(calibration.threshold, 400, releaseLevel(calibration)), presses)).toHaveLength(3)
  })

  it('reports how long the gesture has been held, and whether it can press', () => {
    const trigger = new GestureTrigger(0.5, 400)
    trigger.update(0.8, 0)
    expect(trigger.holdProgress(200)).toBeCloseTo(0.5)
    trigger.update(0.8, 400) // fires
    expect(trigger.isArmed).toBe(false)
    expect(trigger.holdProgress(500)).toBe(0)
    trigger.update(0.1, 600)
    expect(trigger.isArmed).toBe(true)
  })

  it('does not fire right after the face comes back, until it is seen relaxed', () => {
    const trigger = new GestureTrigger(0.5, 400)
    trigger.reset()
    expect(run(trigger, frames(0.8, 1000))).toHaveLength(0)
  })
})

describe('gestureScore', () => {
  it('needs both eyes closed for the eyes gesture', () => {
    expect(gestureScore('eyes', { eyeBlinkLeft: 0.9, eyeBlinkRight: 0.1 })).toBeCloseTo(0.1)
    expect(gestureScore('mouth', { jawOpen: 0.7 })).toBeCloseTo(0.7)
    expect(gestureScore('smile', {})).toBe(0)
  })
})

describe('calibrateGesture', () => {
  it('puts the threshold halfway between rest and gesture', () => {
    const result = calibrateGesture(Array(50).fill(0.1), Array(50).fill(0.7))
    expect(result).toEqual({ rest: 0.1, peak: 0.7, threshold: expect.closeTo(0.4) })
  })

  it('puts the release level between the relaxed face and the threshold', () => {
    expect(releaseLevel({ rest: 0.1, threshold: 0.4 })).toBeCloseTo(0.25)
    expect(releaseLevel({ rest: 0.35, threshold: 0.575 })).toBeGreaterThan(0.35)
  })

  it('refuses a gesture too close to the relaxed face', () => {
    expect(calibrateGesture(Array(50).fill(0.2), Array(50).fill(0.3))).toBeNull()
  })
})

describe('scan speed calibration', () => {
  it('suggests 1.5 × the 90th percentile, at least 1 s', () => {
    expect(percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 90)).toBe(9)
    expect(suggestScanMs([800, 900, 1000, 1100, 1200])).toBe(1800)
    expect(suggestScanMs([200, 250, 300])).toBe(1000)
  })
})
