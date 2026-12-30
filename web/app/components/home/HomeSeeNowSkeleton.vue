<template>
  <div
    class="md:pt-3.5"
    aria-hidden="true"
  >
    <USkeleton class="h-[26px] w-[190px]" />
    <div
      v-for="i in 3"
      :key="i"
      class="mt-6 grid grid-cols-[62px_minmax(0,1fr)] gap-3.5"
      :class="i === 3 ? 'max-md:hidden' : ''"
    >
      <USkeleton class="h-14" />
      <div class="grid content-start gap-2">
        <USkeleton class="h-[18px] w-3/4" />
        <USkeleton class="h-3.5 w-full" />
        <USkeleton class="h-3.5 w-1/2" />
      </div>
    </div>
  </div>
</template>
