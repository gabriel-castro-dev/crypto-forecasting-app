<script setup lang="ts">
import { pt_br as ptBr } from '@nuxt/ui/locale'

const colorMode = useColorMode()

useHead({
  titleTemplate: title => (title ? `${title} · Investclaro` : 'Investclaro'),
  // Barra do navegador no celular: a cor da página (tokens --ic-bg).
  meta: [{ name: 'theme-color', content: () => (colorMode.value === 'dark' ? '#0A1F27' : '#FFFFFF') }],
})
</script>

<template>
  <UApp
    :locale="ptBr"
    :toaster="{ duration: 6000 }"
  >
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
  </UApp>
</template>
