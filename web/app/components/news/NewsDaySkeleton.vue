<template>
  <div
    class="mb-[26px]"
    aria-busy="true"
    role="status"
  >
    <span class="sr-only">Carregando o resumo do dia…</span>
    <div aria-hidden="true">
      <USkeleton class="h-11 w-4/5 md:h-[66px] md:w-3/5" />
      <USkeleton class="mt-3 h-5 w-3/5" />
      <USkeleton class="mt-2.5 h-4 w-2/5" />
      <USkeleton class="mt-8 h-[156px] w-full rounded-panel" />
    </div>
  </div>
</template>
