/** Reaction-time calibration for the scan speed. */

export const CALIBRATION_TRIALS = 8
/** Presses faster than this after the target lights up are anticipations, not reactions. */
export const ANTICIPATION_MS = 150
/** A trial with no press after this long counts as missed. */
export const TRIAL_TIMEOUT_MS = 10_000

const MIN_SCAN_MS = 1000
const MAX_SCAN_MS = 10_000
const MARGIN = 1.5

export interface Calibration {
  participant: string
  reactionMs: number[]
  p90Ms: number
  suggestedMs: number
}

/** Nearest-rank percentile of a non-empty list. */
export function percentile(values: number[], p: number): number {
  const sorted = [...values].sort((a, b) => a - b)
  const rank = Math.ceil((p / 100) * sorted.length)
  return sorted[Math.max(0, rank - 1)]!
}

/**
 * Suggested time per highlighted item: 90% of the measured reactions fit with a 50% margin,
 * rounded up to 100 ms and kept within 1–10 s. A starting heuristic, to be tuned in the pilot.
 */
export function suggestScanMs(reactionMs: number[]): number {
  const raw = percentile(reactionMs, 90) * MARGIN
  return Math.min(MAX_SCAN_MS, Math.max(MIN_SCAN_MS, Math.ceil(raw / 100) * 100))
}
