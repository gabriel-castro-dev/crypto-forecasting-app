<script setup lang="ts">
useThemeFromAccount()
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
      class="min-w-0 flex-1 px-4 pt-5 pb-[calc(var(--ic-tab-bar)+32px)] outline-none md:px-7 md:pt-7 md:pb-18 wide:px-10"
    >
      <div class="mx-auto w-full max-w-[1128px]">
        <ServerWaking />
        <slot />
      </div>
    </main>

    <AppBottomNav />
  </div>
</template>
