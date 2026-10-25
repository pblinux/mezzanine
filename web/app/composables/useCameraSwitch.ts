import { FaceLandmarker } from '@mediapipe/tasks-vision'
import wasmLoaderPath from '@mediapipe/tasks-vision/vision_wasm_internal.js?url'
import wasmBinaryPath from '@mediapipe/tasks-vision/vision_wasm_internal.wasm?url'
import { gestureScore } from '~/utils/gesture'

export type CameraStatus = 'off' | 'loading' | 'ready' | 'no-face' | 'error'
/** Gesture score of a video frame, or null when no face is in view. */
type ScoreListener = (score: number | null, timeMs: number) => void

// One camera and one face model for the whole app. Video frames are analysed in the browser
// and never stored or sent anywhere.
let landmarker: FaceLandmarker | null = null
let stream: MediaStream | null = null
let video: HTMLVideoElement | null = null
let frame = 0
let lastVideoTime = -1
const listeners = new Set<ScoreListener>()

async function loadLandmarker(modelUrl: string): Promise<FaceLandmarker> {
  const options = (delegate: 'GPU' | 'CPU') => ({
    baseOptions: { modelAssetPath: modelUrl, delegate },
    runningMode: 'VIDEO' as const,
    numFaces: 1,
    outputFaceBlendshapes: true,
  })
  const fileset = { wasmLoaderPath, wasmBinaryPath }
  try {
    return await FaceLandmarker.createFromOptions(fileset, options('GPU'))
  }
  catch {
    return await FaceLandmarker.createFromOptions(fileset, options('CPU')) // no WebGL: slower, still works
  }
}

/** A facial gesture read from the camera, as an alternative switch. */
export function useCameraSwitch() {
  const status = useState<CameraStatus>('camera-status', () => 'off')
  const score = useState<number>('camera-score', () => 0)
  const errorMessage = useState<string>('camera-error', () => '')
  const { settings } = useSettings()
  const modelUrl = `${useRuntimeConfig().public.apiBase}/models/face-landmarker`

  function loop() {
    if (!video || !landmarker) return
    if (video.readyState >= 2 && video.currentTime !== lastVideoTime) {
      lastVideoTime = video.currentTime
      const now = performance.now()
      const result = landmarker.detectForVideo(video, now)
      const categories = result.faceBlendshapes?.[0]?.categories
      if (categories) {
        const shapes = Object.fromEntries(categories.map(c => [c.categoryName, c.score]))
        const value = gestureScore(settings.value.cameraGesture, shapes)
        score.value = value
        status.value = 'ready'
        listeners.forEach(listener => listener(value, now))
      }
      else {
        score.value = 0
        status.value = 'no-face'
        listeners.forEach(listener => listener(null, now))
      }
    }
    frame = requestAnimationFrame(loop)
  }

  /** Turn the camera on and start reading the gesture. Safe to call repeatedly. */
  async function start() {
    if (stream) return
    status.value = 'loading'
    errorMessage.value = ''
    try {
      landmarker ??= await loadLandmarker(modelUrl)
      stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480, facingMode: 'user' }, audio: false })
      video = document.createElement('video')
      video.muted = true
      video.playsInline = true
      video.srcObject = stream
      await video.play()
      lastVideoTime = -1
      frame = requestAnimationFrame(loop)
    }
    catch (error) {
      stop()
      status.value = 'error'
      errorMessage.value = error instanceof Error ? error.message : String(error)
    }
  }

  /** Turn the camera off completely, so its light goes off too. */
  function stop() {
    cancelAnimationFrame(frame)
    stream?.getTracks().forEach(track => track.stop())
    stream = null
    if (video) video.srcObject = null
    video = null
    score.value = 0
    if (status.value !== 'error') status.value = 'off'
  }

  /** Receive every frame's gesture score; returns a function that stops listening. */
  function listen(listener: ScoreListener): () => void {
    listeners.add(listener)
    return () => listeners.delete(listener)
  }

  /** The live camera stream, to show a preview. */
  function currentStream(): MediaStream | null {
    return stream
  }

  return { status, score, errorMessage, start, stop, listen, currentStream }
}
