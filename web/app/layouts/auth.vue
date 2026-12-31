<script setup lang="ts">
/** Telas de entrada: a marca de um lado, o formulário do outro. Sem menu. O amarelo vale nos dois temas. */
const route = useRoute()
const showPitch = computed(() => ['/login', '/signup'].includes(route.path))
</script>

<template>
  <div class="grid min-h-dvh content-start md:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] md:content-stretch">
    <div class="flex flex-col bg-sun p-5 text-on-sun md:px-12 md:pt-9 md:pb-10">
      <!-- No amarelo, o círculo da marca some no fundo: é o desenho aprovado. -->
      <img
        src="/brand/horizontal-claro.svg"
        alt="Investclaro"
        class="h-11 w-auto self-start"
      >
      <AppOwl class="m-auto hidden w-[min(18.75rem,70%)] md:block" />
      <p
        class="max-w-[14em] text-[1.3125rem] leading-[1.22] font-bold md:block md:text-[1.875rem] md:leading-[1.18]"
        :class="showPitch ? 'mt-3 mb-1 md:my-0' : 'hidden'"
      >
        Veja o que você tem, o que mudou e o que pode acontecer.
      </p>
      <p class="mt-2.5 hidden md:block">
        Gratuito e de código aberto.
      </p>
    </div>

    <main class="grid content-start justify-items-center px-5 py-8 md:content-center md:p-10">
      <div class="w-full md:max-w-[25rem]">
        <slot />
        <AppLegalLinks class="mt-6" />
      </div>
    </main>
  </div>
</template>
