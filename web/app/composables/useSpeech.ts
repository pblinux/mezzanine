/** Spoken labels through the browser's speech synthesis, when available and enabled. */
export function useSpeech() {
  const supported = import.meta.client && 'speechSynthesis' in window

  function speak(text: string) {
    if (!supported) return
    window.speechSynthesis.cancel() // never queue up stale labels
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
  }

  function cancel() {
    if (supported) window.speechSynthesis.cancel()
  }

  return { supported, speak, cancel }
}
