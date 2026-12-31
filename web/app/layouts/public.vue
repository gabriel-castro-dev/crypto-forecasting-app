<script setup lang="ts">
/** Páginas que abrem sem conta: marca em cima, texto no meio. Sem menu. O amarelo vale nos dois temas. */
</script>

<template>
  <div class="min-h-dvh">
    <header class="bg-sun px-5 py-4 md:px-12">
      <NuxtLink
        to="/"
        class="inline-block"
      >
        <img
          src="/brand/horizontal-claro.svg"
          alt="Investclaro, início"
          class="h-11 w-auto"
        >
      </NuxtLink>
    </header>
    <main class="mx-auto max-w-[42.5rem] px-5 py-8 md:py-12">
      <slot />
    </main>
  </div>
</template>
