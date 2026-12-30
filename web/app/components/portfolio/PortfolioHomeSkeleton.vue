<template>
  <!-- Formato final do Início, para a tela não pular quando os dados chegam. -->
  <div
    class="grid gap-9 wide:grid-cols-[minmax(0,1.75fr)_minmax(300px,1fr)] wide:gap-10"
    aria-hidden="true"
  >
    <div class="grid gap-9">
      <div class="grid gap-3">
        <USkeleton class="h-4 w-28" />
        <USkeleton class="h-11 w-64" />
        <USkeleton class="h-4 w-56" />
      </div>
      <div class="ic-panel grid gap-6 p-5">
        <USkeleton
          v-for="i in 3"
          :key="i"
          class="h-9 w-full"
        />
      </div>
    </div>
    <div class="ic-panel grid content-start gap-5 p-5">
      <USkeleton class="h-6 w-3/5" />
      <USkeleton class="h-4 w-full" />
      <USkeleton class="h-4 w-4/5" />
    </div>
  </div>
</template>
