<template>
  <div
    class="mb-[1.625rem]"
    aria-busy="true"
    role="status"
  >
    <span class="sr-only">Carregando o resumo do dia…</span>
    <div aria-hidden="true">
      <USkeleton class="h-11 w-4/5 md:h-[4.125rem] md:w-3/5" />
      <USkeleton class="mt-3 h-5 w-3/5" />
      <USkeleton class="mt-2.5 h-4 w-2/5" />
      <USkeleton class="mt-8 h-[9.75rem] w-full rounded-panel" />
    </div>
  </div>
</template>
