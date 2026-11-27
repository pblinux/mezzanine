<script setup lang="ts">
// Facilitator setup: who is playing, which condition, and the scanning settings
import { DEFAULT_SETTINGS } from '~/composables/useSettings'
import { GESTURES } from '~/utils/gesture'
import { INSTRUMENTS, instrumentsFor, STYLE_INSTRUMENTS, type Instrument } from '~/utils/instruments'
import { stepSeconds, type NoteEvent } from '~/utils/music'
import { DRUM_SOUNDS, GENERAL_MIDI_DRUMS, type DrumSound } from '~/utils/midi'

const { t } = useI18n()
useHead({ title: () => t('setup.pageTitle') })

const api = useApi()
const audio = useAudio()
const speech = useSpeech()
const serverConfig = useServerConfig()
const { settings, save } = useSettings()

const loadError = ref('')
const participantPattern = '[A-Za-z0-9_\\-]{1,32}'
const participantValid = computed(() => new RegExp(`^${participantPattern}$`).test(settings.value.participant))
const canPrepare = computed(() => audio.ready.value && !!serverConfig.value && participantValid.value)
// With the camera on, it must be set up for this participant and gesture before starting
const cameraCalibration = computed(() => {
  const c = settings.value.cameraCalibration
  return c && c.participant === settings.value.participant && c.gesture === settings.value.cameraGesture ? c : null
})
const cameraReady = computed(() => !settings.value.cameraEnabled || !!cameraCalibration.value)
const canStart = computed(() => canPrepare.value && cameraReady.value)

// Scan time is edited in seconds, stored in milliseconds
const scanSeconds = computed({
  get: () => settings.value.scanMs / 1000,
  set: (value: number) => { settings.value.scanMs = Math.round(value * 1000) },
})

onMounted(async () => {
  try {
    serverConfig.value ??= await api.config()
    // Visitors of the public demo can start right away; nothing is recorded under this ID
    if (serverConfig.value.public_demo && !settings.value.participant) settings.value.participant = 'guest'
    await audio.load(api.soundfontUrl)
  }
  catch {
    loadError.value = t('setup.loadError', { url: useRuntimeConfig().public.apiBase })
  }
})

// A calibration only describes the participant it was measured with
const calibration = computed(() =>
  settings.value.calibration?.participant === settings.value.participant ? settings.value.calibration : null,
)
watch(() => settings.value.participant, (participant) => {
  if (settings.value.calibration && settings.value.calibration.participant !== participant) {
    settings.value.calibration = null
  }
  if (settings.value.cameraCalibration && settings.value.cameraCalibration.participant !== participant) {
    settings.value.cameraCalibration = null
  }
})
watch(() => settings.value.cameraGesture, (gesture) => {
  if (settings.value.cameraCalibration && settings.value.cameraCalibration.gesture !== gesture) {
    settings.value.cameraCalibration = null
  }
})

async function setUpCamera() {
  if (!canPrepare.value) return
  save()
  await audio.unlock()
  await navigateTo('/camera')
}

async function calibrate() {
  if (!canPrepare.value) return
  save()
  await audio.unlock()
  await navigateTo('/calibrate')
}

async function start() {
  if (!canStart.value) return
  save()
  await audio.unlock()
  await navigateTo('/session')
}

function resetDefaults() {
  const { locale, participant } = settings.value
  settings.value = { ...DEFAULT_SETTINGS, locale, participant }
}

// MIDI device (optional): reconnect on its own when the last session used one
const midi = useMidi()
const MIDI_PARTS = ['melody', 'chords', 'drums'] as const
/** Names of the connected devices; most show up as both an input and an output. */
const midiDevices = computed(() => [...new Set([...midi.inputs.value, ...midi.outputs.value].map(p => p.name))].join(', '))
const usesMidi = computed(() => settings.value.midiInput || !!settings.value.midiOutputId)
onMounted(() => {
  if (usesMidi.value) midi.connect()
})

// Drum map: which pad of the device plays each drum sound, learned by hitting the pad
const DRUM_SOUND_NAMES = Object.keys(DRUM_SOUNDS) as DrumSound[]
const learning = ref<DrumSound | null>(null)
let stopLearning = () => {}

function learnDrum(sound: DrumSound) {
  stopLearning()
  if (learning.value === sound) { // pressed again: cancel
    learning.value = null
    return
  }
  learning.value = sound
  stopLearning = midi.listen('', (note) => {
    settings.value.midiDrumMap[sound] = note
    learning.value = null
    stopLearning()
  })
}

/** Play one drum sound on the device, to check the map. */
function tryDrum(sound: DrumSound) {
  const output = midi.output(settings.value.midiOutputId)
  const channel = settings.value.midiChannels.drums
  if (!output || !channel) return
  const note = settings.value.midiDrumMap[sound]
  output.send([0x90 | (channel - 1), note, 110])
  output.send([0x80 | (channel - 1), note, 0], performance.now() + 250)
}

function resetDrumMap() {
  settings.value.midiDrumMap = { ...GENERAL_MIDI_DRUMS }
}

onBeforeUnmount(() => stopLearning())

// Sounds: each style has its instruments, which the facilitator can change and listen to
const INSTRUMENT_NAMES = Object.keys(INSTRUMENTS) as Instrument[]
const styleInstruments = computed(() => STYLE_INSTRUMENTS[settings.value.style])
// One bar up the C major arpeggio over C and G, enough to hear both instruments
const SAMPLE: NoteEvent[] = [60, 64, 67, 72].map(pitch => ({ pitch, duration: 4 }))
const SAMPLE_CHORDS = [{ name: 'C', pitches: [36, 52, 55, 60] }, { name: 'G', pitches: [43, 55, 59, 62] }]

function listenToInstruments() {
  if (!serverConfig.value) return
  audio.setInstruments(instrumentsFor(settings.value.style, { melody: settings.value.melodyInstrument, chords: settings.value.chordInstrument }))
  audio.play(SAMPLE, stepSeconds(settings.value.bpm, serverConfig.value.steps_per_beat), {
    chords: settings.value.accompaniment ? SAMPLE_CHORDS : [],
    stepsPerChord: 8,
  })
}

// The language applies right away, so remember it right away too
watch(() => settings.value.locale, save)
</script>

<template>
  <main class="setup">
    <h1>Mezzanine</h1>
    <div class="brand-stripe title-stripe" aria-hidden="true">
      <span /><span /><span /><span />
    </div>
    <p class="intro">
      {{ t('setup.intro') }}
    </p>

    <p v-if="serverConfig?.public_demo" class="notice">
      {{ t('setup.publicDemo') }}
    </p>

    <p v-if="loadError" class="error" role="alert">
      {{ loadError }}
    </p>
    <p v-else role="status" class="status">
      {{ audio.ready.value ? t('setup.ready') : t('setup.loading') }}
    </p>

    <form @submit.prevent="start">
      <label class="language">
        {{ t('setup.language') }}
        <select v-model="settings.locale">
          <option value="es" lang="es">Español</option>
          <option value="en" lang="en">English</option>
        </select>
      </label>

      <fieldset>
        <legend>{{ t('setup.session') }}</legend>
        <label>
          {{ t('setup.participant') }}
          <input
            v-model.trim="settings.participant"
            required
            :pattern="participantPattern"
            autocomplete="off"
            aria-describedby="participant-help"
          >
        </label>
        <p id="participant-help" class="help">
          {{ t('setup.participantHelp') }}
        </p>

        <div role="radiogroup" aria-labelledby="condition-label" class="radios">
          <span id="condition-label">{{ t('setup.condition') }}</span>
          <label><input v-model="settings.condition" type="radio" value="ai"> {{ t('setup.conditionAi') }}</label>
          <label><input v-model="settings.condition" type="radio" value="direct"> {{ t('setup.conditionDirect') }}</label>
        </div>
      </fieldset>

      <fieldset>
        <legend>{{ t('setup.scanning') }}</legend>
        <label>
          {{ t('setup.scanTime') }}
          <input v-model.number="scanSeconds" type="number" min="0.5" max="10" step="0.1" required>
        </label>
        <div class="calibration">
          <p v-if="calibration" class="help-inline">
            {{ t('setup.calibrated', {
              p90: (calibration.p90Ms / 1000).toFixed(1),
              suggested: (calibration.suggestedMs / 1000).toFixed(1),
            }) }}
          </p>
          <p v-else class="help-inline">
            {{ t('setup.notCalibrated') }}
          </p>
          <button type="button" class="secondary" :disabled="!canPrepare" @click="calibrate">
            {{ calibration ? t('setup.calibrateAgain') : t('setup.calibrate') }}
          </button>
        </div>
        <label>
          {{ t('setup.ignoreRepeat') }}
          <input v-model.number="settings.ignoreRepeatMs" type="number" min="0" max="2000" step="50" required>
        </label>
        <label>
          {{ t('setup.itemLoops') }}
          <input v-model.number="settings.itemLoops" type="number" min="1" max="5" required>
        </label>
        <label class="checkbox">
          <input v-model="settings.voice" type="checkbox" :disabled="!speech.supported">
          {{ t('setup.voice') }}
        </label>
      </fieldset>

      <fieldset>
        <legend>{{ t('setup.cameraLegend') }}</legend>
        <label class="checkbox">
          <input v-model="settings.cameraEnabled" type="checkbox" aria-describedby="camera-privacy">
          {{ t('setup.camera') }}
        </label>
        <p id="camera-privacy" class="help-inline">
          {{ t('setup.cameraPrivacy') }}
        </p>
        <template v-if="settings.cameraEnabled">
          <label>
            {{ t('setup.gesture') }}
            <select v-model="settings.cameraGesture">
              <option v-for="gesture in GESTURES" :key="gesture" :value="gesture">
                {{ t(`gestures.${gesture}`) }}
              </option>
            </select>
          </label>
          <label class="checkbox">
            <input v-model="settings.cameraPreview" type="checkbox">
            {{ t('setup.cameraPreview') }}
          </label>
          <label>
            {{ t('setup.holdMs') }}
            <input v-model.number="settings.cameraHoldMs" type="number" min="150" max="3000" step="50" required>
          </label>
          <div class="calibration">
            <p v-if="cameraCalibration" class="help-inline">
              {{ t('setup.cameraCalibrated', { threshold: Math.round(cameraCalibration.threshold * 100) }) }}
            </p>
            <p v-else class="help-inline" :class="{ warning: participantValid }">
              {{ t('setup.cameraNotCalibrated') }}
            </p>
            <button type="button" class="secondary" :disabled="!canPrepare" @click="setUpCamera">
              {{ t('setup.cameraSetup') }}
            </button>
          </div>
        </template>
      </fieldset>

      <fieldset>
        <legend>{{ t('midi.legend') }}</legend>
        <p class="help-inline">
          {{ t('midi.intro') }}
        </p>
        <p v-if="midi.status.value === 'unsupported'" class="help-inline warning">
          {{ t('midi.unsupported') }}
        </p>
        <template v-else-if="midi.status.value !== 'ready'">
          <p v-if="midi.status.value === 'denied'" class="help-inline warning" role="status">
            {{ t('midi.denied') }}
          </p>
          <div>
            <button type="button" class="secondary" :disabled="midi.status.value === 'connecting'" @click="midi.connect()">
              {{ t('midi.connect') }}
            </button>
          </div>
        </template>
        <template v-else>
          <p class="help-inline" role="status">
            {{ midiDevices ? t('midi.found', { devices: midiDevices }) : t('midi.none') }}
          </p>
          <label class="checkbox">
            <input v-model="settings.midiInput" type="checkbox">
            {{ t('midi.input') }}
          </label>
          <label v-if="settings.midiInput">
            {{ t('midi.inputDevice') }}
            <select v-model="settings.midiInputId">
              <option value="">{{ t('midi.anyDevice') }}</option>
              <option v-for="port in midi.inputs.value" :key="port.id" :value="port.id">
                {{ port.name }}
              </option>
            </select>
          </label>
          <label>
            {{ t('midi.output') }}
            <select v-model="settings.midiOutputId" aria-describedby="midi-output-help">
              <option value="">{{ t('midi.thisComputer') }}</option>
              <option v-for="port in midi.outputs.value" :key="port.id" :value="port.id">
                {{ port.name }}
              </option>
            </select>
          </label>
          <template v-if="settings.midiOutputId">
            <p id="midi-output-help" class="help">
              {{ t('midi.outputHelp') }}
            </p>
            <label v-for="part in MIDI_PARTS" :key="part">
              {{ t(`midi.part.${part}`) }}
              <select v-model.number="settings.midiChannels[part]">
                <option :value="0">{{ t('midi.thisComputer') }}</option>
                <option v-for="channel in 16" :key="channel" :value="channel">
                  {{ t('midi.channel', { n: channel }) }}
                </option>
              </select>
            </label>
            <fieldset v-if="settings.midiChannels.drums" class="drum-map">
              <legend>{{ t('midi.drumMap') }}</legend>
              <p class="help-inline">
                {{ t('midi.drumMapHelp') }}
              </p>
              <div v-for="sound in DRUM_SOUND_NAMES" :key="sound" class="drum-row">
                <label :for="`drum-${sound}`">{{ t(`midi.drum.${sound}`) }}</label>
                <input :id="`drum-${sound}`" v-model.number="settings.midiDrumMap[sound]" type="number" min="0" max="127" required>
                <button type="button" class="secondary" :aria-pressed="learning === sound" @click="learnDrum(sound)">
                  {{ learning === sound ? t('midi.learning') : t('midi.learn') }}
                </button>
                <button type="button" class="secondary" @click="tryDrum(sound)">
                  {{ t('midi.tryDrum') }}
                </button>
              </div>
              <p class="sr-only" aria-live="polite">
                {{ learning ? t('midi.learningFor', { sound: t(`midi.drum.${learning}`) }) : '' }}
              </p>
              <div>
                <button type="button" class="secondary" @click="resetDrumMap">
                  {{ t('midi.resetDrumMap') }}
                </button>
              </div>
            </fieldset>
          </template>
        </template>
      </fieldset>

      <fieldset>
        <legend>{{ t('setup.music') }}</legend>
        <label>
          {{ t('setup.candidates') }}
          <select v-model.number="settings.candidates">
            <option
              v-for="n in [2, 3, 4]"
              :key="n"
              :value="n"
            >
              {{ n }}
            </option>
          </select>
        </label>
        <label>
          {{ t('setup.style') }}
          <select v-model="settings.style" aria-describedby="style-help">
            <option value="folk">{{ t('setup.styleFolk') }}</option>
            <option value="pop">{{ t('setup.stylePop') }}</option>
            <option value="chorale">{{ t('setup.styleChorale') }}</option>
          </select>
        </label>
        <p id="style-help" class="help">
          {{ t('setup.styleHelp') }}
        </p>
        <label>
          {{ t('setup.notes') }}
          <select v-model="settings.scale" aria-describedby="scale-help">
            <option value="any">{{ t('setup.scaleAny') }}</option>
            <option value="major">{{ t('setup.scaleMajor') }}</option>
            <option value="pentatonic">{{ t('setup.scalePentatonic') }}</option>
          </select>
        </label>
        <p id="scale-help" class="help">
          {{ t('setup.scaleHelp') }}
        </p>
        <label>
          {{ t('setup.phraseLength') }}
          <select v-model.number="settings.phraseLength" aria-describedby="phrase-help">
            <option :value="4">4</option>
            <option :value="8">8</option>
          </select>
        </label>
        <p id="phrase-help" class="help">
          {{ t('setup.phraseHelp') }}
        </p>
        <label>
          {{ t('setup.melodyInstrument') }}
          <select v-model="settings.melodyInstrument">
            <option :value="null">{{ t('setup.styleInstrument', { instrument: t(`instruments.${styleInstruments.melody}`) }) }}</option>
            <option v-for="name in INSTRUMENT_NAMES" :key="name" :value="name">
              {{ t(`instruments.${name}`) }}
            </option>
          </select>
        </label>
        <label class="checkbox">
          <input v-model="settings.accompaniment" type="checkbox">
          {{ t('setup.accompaniment') }}
        </label>
        <label v-if="settings.accompaniment">
          {{ t('setup.chordInstrument') }}
          <select v-model="settings.chordInstrument">
            <option :value="null">{{ t('setup.styleInstrument', { instrument: t(`instruments.${styleInstruments.chords}`) }) }}</option>
            <option v-for="name in INSTRUMENT_NAMES" :key="name" :value="name">
              {{ t(`instruments.${name}`) }}
            </option>
          </select>
        </label>
        <div>
          <button type="button" class="secondary" :disabled="!audio.ready.value" @click="listenToInstruments">
            {{ t('setup.listenInstruments') }}
          </button>
        </div>
        <label class="checkbox">
          <input v-model="settings.drums" type="checkbox">
          {{ t('setup.drums') }}
        </label>
        <label>
          {{ t('setup.tempo') }}
          <input v-model.number="settings.bpm" type="number" min="40" max="200" required>
        </label>
      </fieldset>

      <p v-if="canPrepare && !cameraReady" class="help-inline warning" role="status">
        {{ t('setup.cameraNeeded') }}
      </p>
      <div class="actions">
        <button type="submit" :disabled="!canStart">
          {{ t('setup.start') }}
        </button>
        <button type="button" class="secondary" @click="resetDefaults">
          {{ t('setup.reset') }}
        </button>
      </div>
    </form>
  </main>
</template>

<style scoped>
.setup {
  max-width: 40rem;
  margin: 0 auto;
  padding: 2rem 1rem 4rem;
}
h1 {
  margin: 0 0 0.5rem;
  font-size: 2.5rem;
}
.title-stripe {
  max-width: 12rem;
  margin-bottom: 1rem;
}
.intro {
  margin-top: 0;
  font-size: 1.15rem;
}
.status {
  color: var(--muted);
}
.notice {
  padding: 0.75rem 1rem;
  border: 3px solid var(--accent);
  border-radius: var(--radius);
  background: var(--surface);
}
.error {
  padding: 0.75rem 1rem;
  border: 3px solid var(--danger);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--danger);
  font-weight: 600;
}
fieldset {
  display: grid;
  gap: 1rem;
  margin: 0 0 1.5rem;
  padding: 1rem 1.25rem 1.25rem;
  border: 2px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
}
legend {
  padding: 0 0.5rem;
  font-weight: 700;
  font-size: 1.1rem;
}
/* Each section gets a color from the option palette, as a thick top edge (decorative) */
form > fieldset:nth-of-type(4n + 1) { border-top: 0.4rem solid var(--option-1); }
form > fieldset:nth-of-type(4n + 2) { border-top: 0.4rem solid var(--option-2); }
form > fieldset:nth-of-type(4n + 3) { border-top: 0.4rem solid var(--option-3); }
form > fieldset:nth-of-type(4n + 4) { border-top: 0.4rem solid var(--option-4); }
label {
  display: grid;
  gap: 0.25rem;
  font-weight: 600;
}
input:not([type='radio'], [type='checkbox']),
select {
  min-height: 2.75rem;
  padding: 0.25rem 0.75rem;
  border: 2px solid var(--border);
  border-radius: 0.5rem;
  font: inherit;
  background: var(--surface);
  color: var(--text);
}
.help {
  margin: -0.75rem 0 0;
  color: var(--muted);
  font-size: 0.9rem;
}
.help-inline.warning {
  color: var(--danger);
  font-weight: 600;
}
.language {
  max-width: 16rem;
  margin-bottom: 1.5rem;
}
.calibration {
  display: grid;
  justify-items: start;
  gap: 0.5rem;
}
.help-inline {
  margin: 0;
  color: var(--muted);
}
.radios {
  display: grid;
  gap: 0.5rem;
}
.radios > span {
  font-weight: 600;
}
.radios label,
.checkbox {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-weight: 400;
}
input[type='radio'],
input[type='checkbox'] {
  width: 1.5rem;
  height: 1.5rem;
}
.drum-map {
  margin: 0;
  gap: 0.75rem;
}
.drum-row {
  display: grid;
  grid-template-columns: 8rem 6rem auto auto;
  gap: 0.5rem;
  align-items: center;
  justify-content: start;
}
.drum-row label {
  font-weight: 600;
}
@media (max-width: 36rem) {
  .drum-row {
    grid-template-columns: 1fr 1fr;
  }
}
.actions {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}
</style>
