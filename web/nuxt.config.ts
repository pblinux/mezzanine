// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  // Client-only app: scanning, audio and timing all run in the browser
  ssr: false,
  app: {
    head: {
      htmlAttrs: { lang: 'en' },
      title: 'Mezzanine',
    },
  },
  runtimeConfig: {
    public: {
      // Local FastAPI server; override with NUXT_PUBLIC_API_BASE
      apiBase: 'http://localhost:8000',
    },
  },
})
