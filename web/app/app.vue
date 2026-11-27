<script setup lang="ts">
import '~/assets/main.css'

const { setLocale, localeProperties } = useI18n()
const { settings } = useSettings()

watch(() => settings.value.locale, locale => setLocale(locale), { immediate: true })
// Screen readers choose their pronunciation from the page language
// The highlight style applies to every page, so it is set on the root element
useHead({
  htmlAttrs: {
    lang: () => localeProperties.value.language ?? 'en-US',
    class: () => (settings.value.highlightStyle === 'neutral' ? 'highlight-neutral' : ''),
  },
})
</script>

<template>
  <NuxtRouteAnnouncer />
  <NuxtPage />
</template>
