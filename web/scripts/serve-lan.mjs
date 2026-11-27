/**
 * Serve the production build to other devices on the local network (a phone, a tablet), over
 * HTTPS: browsers only allow the audio engine, the camera and MIDI on secure pages, so plain
 * http://192.168.x.x would never load the sounds.
 *
 *   pnpm build && pnpm preview:lan
 *
 * Uses a self-signed certificate for this computer's address, created once in .lan-cert/
 * (gitignored). Each device shows a warning the first time; accept it to continue. The API stays
 * on localhost: this server forwards /api to it (nuxt.config.ts), so start it as usual.
 */
import { execFileSync, spawn } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { networkInterfaces } from 'node:os'
import { join } from 'node:path'

const PORT = process.env.PORT ?? '3443'
const root = join(import.meta.dirname, '..')
const server = join(root, '.output', 'server', 'index.mjs')
if (!existsSync(server)) {
  console.error('No build found. Run "pnpm build" first.')
  process.exit(1)
}

const address = Object.values(networkInterfaces()).flat()
  .find(i => i && i.family === 'IPv4' && !i.internal)?.address
if (!address) {
  console.error('This computer has no local network address. Is it connected to a network?')
  process.exit(1)
}

// One certificate per address: make a new one if the computer joined another network
const dir = join(root, '.lan-cert')
const keyFile = join(dir, 'key.pem')
const certFile = join(dir, 'cert.pem')
const addressFile = join(dir, 'address')
if (!existsSync(certFile) || !existsSync(addressFile) || readFileSync(addressFile, 'utf8') !== address) {
  mkdirSync(dir, { recursive: true })
  execFileSync('openssl', [
    'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '30',
    '-keyout', keyFile, '-out', certFile,
    '-subj', '/CN=Mezzanine on the local network',
    '-addext', `subjectAltName=IP:${address},DNS:localhost`,
  ], { stdio: 'ignore' })
  writeFileSync(addressFile, address)
}

console.log(`Mezzanine on the local network: https://${address}:${PORT}`)
console.log('Accept the certificate warning on each device the first time. Keep the API running.')
spawn(process.execPath, [server], {
  stdio: 'inherit',
  env: {
    ...process.env,
    NITRO_HOST: '0.0.0.0',
    NITRO_PORT: PORT,
    NITRO_SSL_CERT: readFileSync(certFile, 'utf8'),
    NITRO_SSL_KEY: readFileSync(keyFile, 'utf8'),
  },
})
