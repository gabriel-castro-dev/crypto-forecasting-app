<script setup lang="ts">
/** Telas de entrada: marca de um lado, formulário do outro. Sem menu e sem vídeo. */
const route = useRoute()
const PITCH = 'Veja o que você tem, o que mudou e o que pode acontecer.'
const showPitch = computed(() => ['/login', '/signup'].includes(route.path))
</script>

<template>
  <div class="grid min-h-dvh content-start md:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] md:content-stretch">
    <div class="flex bg-brand p-5 text-brand-paper md:flex-col md:justify-between md:gap-8 md:px-13 md:py-11">
      <AppBrand
        on-brand
        class="h-10 self-start"
      />
      <img
        src="/brand/simbolo-escuro.svg"
        alt=""
        class="m-auto hidden w-[min(300px,70%)] md:block"
      >
      <div class="hidden md:block">
        <p class="max-w-[22ch] text-2xl leading-[1.3] font-[550] tracking-[-0.01em]">
          {{ PITCH }}
        </p>
        <p class="mt-3.5 text-[0.8125rem] opacity-80">
          Gratuito e de código aberto.
        </p>
      </div>
    </div>

    <main class="grid content-start justify-items-center px-5 py-7 md:content-center md:px-6 md:py-10">
      <p
        v-if="showPitch"
        class="mb-6 w-full max-w-[380px] text-lg leading-[1.35] font-[550] md:hidden"
      >
        {{ PITCH }}
      </p>
      <div class="w-full max-w-[380px]">
        <slot />
      </div>
    </main>
  </div>
</template>
