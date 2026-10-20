/** Spoken labels through the browser's speech synthesis, when available and enabled. */
export function useSpeech() {
  const supported = import.meta.client && 'speechSynthesis' in window
  const { localeProperties } = useI18n()

  function speak(text: string) {
    if (!supported) return
    window.speechSynthesis.cancel() // never queue up stale labels
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = localeProperties.value.language ?? 'en-US' // so the voice speaks the interface's language
    window.speechSynthesis.speak(utterance)
  }

  function cancel() {
    if (supported) window.speechSynthesis.cancel()
  }

  return { supported, speak, cancel }
}
