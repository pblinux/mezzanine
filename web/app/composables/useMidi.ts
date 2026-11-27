/**
 * MIDI devices through Web MIDI (Chrome and Edge): any note from an input works as the switch,
 * and the music can be played on an output, such as a hardware sampler or synth.
 *
 * Optional and off by default: the app never depends on a device being connected.
 */
import { channelOf, EchoFilter, isNoteOn } from '~/utils/midi'

export interface MidiPort {
  id: string
  name: string
}

export type MidiStatus = 'unsupported' | 'off' | 'connecting' | 'ready' | 'denied'

// One MIDI connection for the whole app
let access: MIDIAccess | null = null
let connecting: Promise<boolean> | null = null
const pressListeners = new Set<(inputId: string, note: number) => void>()
const echoes = new EchoFilter()

function onMessage(this: MIDIInput, event: MIDIMessageEvent) {
  const data = event.data
  // Only note-ons press; note-offs, clock and controllers are ignored
  if (!data || !isNoteOn(data) || echoes.isEcho(channelOf(data), data[1]!, event.timeStamp)) return
  for (const listener of pressListeners) listener(this.id, data[1]!)
}

export function useMidi() {
  const supported = import.meta.client && 'requestMIDIAccess' in navigator
  const status = useState<MidiStatus>('midi-status', () => (supported ? 'off' : 'unsupported'))
  const inputs = useState<MidiPort[]>('midi-inputs', () => [])
  const outputs = useState<MidiPort[]>('midi-outputs', () => [])

  function refresh() {
    if (!access) return
    inputs.value = [...access.inputs.values()].map(p => ({ id: p.id, name: p.name ?? p.id }))
    outputs.value = [...access.outputs.values()].map(p => ({ id: p.id, name: p.name ?? p.id }))
    for (const input of access.inputs.values()) input.onmidimessage = onMessage
  }

  /** Ask the browser for MIDI access (it may ask the person); resolves whether it was granted. */
  function connect(): Promise<boolean> {
    if (!supported) return Promise.resolve(false)
    if (access) return Promise.resolve(true)
    status.value = 'connecting'
    connecting ??= navigator.requestMIDIAccess({ sysex: false }).then(
      (granted) => {
        access = granted
        access.onstatechange = refresh // devices plugged in or out
        refresh()
        status.value = 'ready'
        return true
      },
      () => {
        connecting = null
        status.value = 'denied'
        return false
      },
    )
    return connecting
  }

  /**
   * Call onPress with the note for every note played on the input with this id, or on any
   * input if id is empty. Returns a function that stops listening.
   */
  function listen(inputId: string, onPress: (note: number) => void): () => void {
    const listener = (id: string, note: number) => {
      if (!inputId || id === inputId) onPress(note)
    }
    pressListeners.add(listener)
    return () => pressListeners.delete(listener)
  }

  function output(id: string): MIDIOutput | null {
    return (id && access?.outputs.get(id)) || null
  }

  function portName(ports: MidiPort[], id: string) {
    return ports.find(p => p.id === id)?.name ?? ''
  }

  return { supported, status, inputs, outputs, connect, listen, output, portName }
}

/** Remember a note sent to a device, so the device echoing it back isn't taken as a press. */
export function noteSentToMidi(channel: number, pitch: number, time: number) {
  echoes.noteSent(channel, pitch, time)
}
