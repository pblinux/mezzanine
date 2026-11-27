/**
 * Facial gestures as a switch: which gestures, when one counts as a press, and how to calibrate it.
 *
 * Scores come from MediaPipe's face blendshapes (0 = neutral, 1 = fully expressed).
 */
import { percentile } from './calibration'

export type Gesture = 'mouth' | 'eyebrows' | 'smile' | 'eyes'
export const GESTURES: Gesture[] = ['mouth', 'eyebrows', 'smile', 'eyes']

/** A gesture's score from the blendshape scores of one video frame. */
export function gestureScore(gesture: Gesture, blendshapes: Record<string, number>): number {
  const b = (name: string) => blendshapes[name] ?? 0
  switch (gesture) {
    case 'mouth':
      return b('jawOpen')
    case 'eyebrows':
      return Math.max(b('browInnerUp'), (b('browOuterUpLeft') + b('browOuterUpRight')) / 2)
    case 'smile':
      return (b('mouthSmileLeft') + b('mouthSmileRight')) / 2
    case 'eyes':
      // Both eyes: a wink or a single drooping eyelid doesn't count
      return Math.min(b('eyeBlinkLeft'), b('eyeBlinkRight'))
  }
}

/** Default time a gesture must be held, in milliseconds: longer than a natural blink (~150 ms). */
export const DEFAULT_HOLD_MS = 400
/** Without a calibration, the score must drop below this share of the threshold to re-arm. */
export const RELEASE_RATIO = 0.6

/**
 * Turns a stream of gesture scores into presses.
 *
 * A press fires once the score has stayed at or above the threshold for holdMs; then the face
 * has to relax (below the release level) before another press can fire. Holding the gesture
 * never repeats presses, and short twitches never reach the hold time.
 *
 * The release level must sit above the person's relaxed face, or the trigger never re-arms:
 * use releaseLevel() with their calibration.
 */
export class GestureTrigger {
  private aboveSince: number | null = null
  private armed = true

  constructor(public threshold: number, public holdMs = DEFAULT_HOLD_MS, public release = threshold * RELEASE_RATIO) {}

  /** Whether the next hold can press: false until the face has relaxed after a press. */
  get isArmed() {
    return this.armed
  }

  /** How much of the hold time the current gesture has been held, from 0 to 1. */
  holdProgress(timeMs: number): number {
    if (!this.armed || this.aboveSince === null) return 0
    return Math.min(1, (timeMs - this.aboveSince) / this.holdMs)
  }

  /** Feed one score; returns true when it completes a press. */
  update(score: number, timeMs: number): boolean {
    if (score < this.release) this.armed = true
    if (score < this.threshold) {
      this.aboveSince = null
      return false
    }
    this.aboveSince ??= timeMs
    if (this.armed && timeMs - this.aboveSince >= this.holdMs) {
      this.armed = false
      return true
    }
    return false
  }

  /** Forget the current gesture, e.g. when the face leaves the camera. */
  reset() {
    this.aboveSince = null
    this.armed = false // the face must be seen relaxed before the next press
  }
}

/** Separation needed between a relaxed face and the gesture for the camera to tell them apart. */
export const MIN_SEPARATION = 0.15

export interface CameraCalibration {
  participant: string
  gesture: Gesture
  /** Score of the relaxed face (95th percentile). */
  rest: number
  /** Score while doing the gesture (median). */
  peak: number
  threshold: number
}

/**
 * Level the face must drop below after a press: halfway between the relaxed face and the
 * threshold, so a relaxed face always re-arms the trigger, whatever its own score.
 */
export function releaseLevel(calibration: { rest: number, threshold: number }): number {
  return calibration.rest + (calibration.threshold - calibration.rest) / 2
}

/**
 * Threshold halfway between a relaxed face and the gesture, from scores recorded during each;
 * null when they are too close to tell apart reliably.
 */
export function calibrateGesture(restScores: number[], gestureScores: number[]): { rest: number, peak: number, threshold: number } | null {
  if (!restScores.length || !gestureScores.length) return null
  const rest = percentile(restScores, 95)
  const peak = percentile(gestureScores, 50)
  if (peak - rest < MIN_SEPARATION) return null
  return { rest, peak, threshold: rest + (peak - rest) / 2 }
}
