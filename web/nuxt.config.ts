// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  // Client-only app: scanning, audio and timing all run in the browser
  ssr: false,
  modules: ['@nuxtjs/i18n'],
  app: {
    head: {
      title: 'Mezzanine',
    },
  },
  i18n: {
    // The language is a session setting (chosen on the setup page, stored with the settings), not part of the URL
    strategy: 'no_prefix',
    detectBrowserLanguage: false,
    defaultLocale: 'en',
    locales: [
      { code: 'en', language: 'en-US', name: 'English', file: 'en.json' },
      { code: 'es', language: 'es-ES', name: 'Español', file: 'es.json' },
    ],
  },
  runtimeConfig: {
    public: {
      // Local FastAPI server; override with NUXT_PUBLIC_API_BASE
      apiBase: 'http://localhost:8000',
    },
  },
})
