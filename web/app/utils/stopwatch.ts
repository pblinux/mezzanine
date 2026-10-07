/** Measures active time with performance.now(), leaving out paused stretches. */
export class Stopwatch {
  private elapsed = 0
  private since: number | null = null

  /** Restart from zero and run. */
  reset() {
    this.elapsed = 0
    this.since = performance.now()
  }

  pause() {
    if (this.since !== null) this.elapsed += performance.now() - this.since
    this.since = null
  }

  resume() {
    this.since ??= performance.now()
  }

  seconds(): number {
    const running = this.since === null ? 0 : performance.now() - this.since
    return Math.round(this.elapsed + running) / 1000
  }
}
