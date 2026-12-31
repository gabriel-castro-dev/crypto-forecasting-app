<script setup lang="ts">
useThemeFromAccount()
provideNotifications()
</script>

<template>
  <div class="flex min-h-dvh">
    <a
      href="#conteudo"
      class="sr-only z-50 rounded-control bg-primary px-4 py-3 text-inverted focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
    >Ir para o conteúdo</a>

    <AppSidebar />

    <main
      id="conteudo"
      tabindex="-1"
      class="min-w-0 flex-1 px-4 pt-2.5 pb-[calc(var(--ic-tab-bar)+1.75rem)] outline-none md:px-8 md:pt-[1.375rem] md:pb-12 desk:px-10 big:px-16 big:pt-8"
    >
      <div class="mx-auto w-full max-w-[78.5rem] big:max-w-[92rem]">
        <ServerWaking />
        <slot />
      </div>
    </main>

    <AppBottomNav />
  </div>
</template>
