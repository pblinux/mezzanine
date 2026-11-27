/**
 * Accessibility audit: runs axe-core (WCAG 2.0–2.2 A/AA rules and best practices) on every state
 * of the interface, in English and Spanish, driving a real session with the keyboard switch.
 *
 * Needs the API and the interface running (`pnpm preview`), and a Chromium-based browser:
 *
 *   CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" pnpm audit:a11y
 *
 * It starts a real session for participant "a11y-audit", so it writes session logs to
 * pilot/sessions/. Exits with 1 if any state has violations.
 */
import { AxePuppeteer } from '@axe-core/puppeteer'
import puppeteer from 'puppeteer-core'

const BASE = process.env.BASE_URL ?? 'http://localhost:3000'
const CHROME_PATH = process.env.CHROME_PATH
if (!CHROME_PATH) {
  console.error('Set CHROME_PATH to a Chromium-based browser executable.')
  process.exit(2)
}

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']
const LABELS = {
  en: { calibrate: 'Calibrate scan speed', camera: 'Set up camera', start: 'Start session', options: 'Options', controls: 'Controls', option: 'Option 1', finish: 'Finish' },
  es: { calibrate: 'Calibrar velocidad de escaneo', camera: 'Configurar cámara', start: 'Iniciar sesión', options: 'Opciones', controls: 'Controles', option: 'Opción 1', finish: 'Terminar' },
}

const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms))
const results = []

async function audit(page, state) {
  const { violations, passes } = await new AxePuppeteer(page).withTags(TAGS).analyze()
  results.push({ state, violations, passes: passes.length })
}

/** Open the setup page, wait for the sounds, and press one of its buttons. */
async function fromSetup(page, label) {
  await page.goto(BASE, { waitUntil: 'networkidle0' })
  await page.waitForFunction(() => /Sounds loaded|Sonidos cargados/.test(document.body.innerText), { timeout: 30_000 })
  for (const button of await page.$$('button')) {
    if ((await button.evaluate(e => e.textContent.trim())) === label) {
      await button.click()
      await sleep(1500)
      return
    }
  }
  throw new Error(`No button "${label}" on the setup page`)
}

function highlighted(page) {
  // Any whitespace (labels may use non-breaking spaces) counts as one space
  return page.$$eval('.scan-target.highlighted', elements => elements.map(e => e.textContent.replace(/\s+/g, ' ').trim()).join(' | '))
}

/** Press the switch (space bar) when the highlighted text starts with the given text. */
async function pressOn(page, text, timeout = 30_000) {
  const start = Date.now()
  while (Date.now() - start < timeout) {
    if ((await highlighted(page)).startsWith(`▶${text}`)) {
      await page.keyboard.press('Space')
      await sleep(250)
      return
    }
    await sleep(100)
  }
  throw new Error(`"${text}" was never highlighted`)
}

async function setSettings(page, changes) {
  await page.evaluate((changes) => {
    const settings = JSON.parse(localStorage.getItem('mezzanine.settings') ?? '{}')
    localStorage.setItem('mezzanine.settings', JSON.stringify({ ...settings, ...changes }))
  }, changes)
}

const browser = await puppeteer.launch({
  executablePath: CHROME_PATH,
  headless: true,
  // A fake camera, so the camera page can be audited without one
  args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'],
})

try {
  for (const [locale, label] of Object.entries(LABELS)) {
    const page = await browser.newPage()
    await page.setViewport({ width: 1280, height: 800 })
    await page.goto(BASE)
    await setSettings(page, { locale, participant: 'a11y-audit', scanMs: 700, cameraEnabled: true })
    await page.goto(BASE, { waitUntil: 'networkidle0' })
    await sleep(1500)
    await audit(page, `${locale}: setup`)
    // Collapsed sections hide their content from the audit: open them all and audit again
    await page.$$eval('details', sections => sections.forEach((section) => { section.open = true }))
    await audit(page, `${locale}: setup, every section open`)

    await fromSetup(page, label.calibrate)
    await audit(page, `${locale}: calibration`)
    await fromSetup(page, label.camera)
    await sleep(3000)
    await audit(page, `${locale}: camera setup`)

    await setSettings(page, { cameraEnabled: false })
    await fromSetup(page, label.start)
    await audit(page, `${locale}: session, scanning groups`)
    await pressOn(page, label.options)
    await audit(page, `${locale}: session, scanning options`)
    await pressOn(page, label.option)
    await sleep(1500)
    await page.keyboard.press('Escape')
    await sleep(400)
    await audit(page, `${locale}: session, paused`)
    await page.keyboard.press('Space')
    await pressOn(page, label.controls)
    await pressOn(page, label.finish)
    await sleep(1500)
    await audit(page, `${locale}: session, finished`)
    await page.close()
  }
}
finally {
  await browser.close()
}

let failed = false
for (const { state, violations, passes } of results) {
  console.log(`${state}: ${violations.length} violations, ${passes} rules passed`)
  for (const v of violations) {
    failed = true
    console.log(`  - ${v.id} (${v.impact}, ${v.nodes.length} elements): ${v.help}`)
  }
}
process.exit(failed ? 1 : 0)
