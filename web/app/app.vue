<script setup lang="ts">
import '~/assets/main.css'

const { setLocale, localeProperties } = useI18n()
const { settings } = useSettings()

watch(() => settings.value.locale, locale => setLocale(locale), { immediate: true })
// Screen readers choose their pronunciation from the page language
useHead({ htmlAttrs: { lang: () => localeProperties.value.language ?? 'en-US' } })
</script>

<template>
  <NuxtRouteAnnouncer />
  <NuxtPage />
</template>
