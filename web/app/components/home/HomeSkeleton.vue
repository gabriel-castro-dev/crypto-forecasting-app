<script setup lang="ts">
/** Formato final do Início, para a tela não pular quando os dados chegam. */
const BARS = [102, 37, 133, 78, 156, 68, 170, 24, 119, 165, 44, 161]
</script>

<template>
  <div
    class="grid gap-8 md:gap-11"
    aria-hidden="true"
  >
    <div class="grid gap-8 wide:grid-cols-[minmax(0,1.75fr)_minmax(300px,1fr)] desk:grid-cols-[776px_minmax(0,1fr)] wide:gap-[52px]">
      <div>
        <USkeleton class="mt-3 h-12 w-60 md:h-16 md:w-90" />
        <USkeleton class="mt-3 h-5 w-full max-w-[520px]" />
        <USkeleton class="mt-2 h-4 w-4/5 max-w-[400px]" />
        <div class="mt-8 max-wide:hidden">
          <USkeleton class="h-[26px] w-[300px]" />
          <div class="mt-5 flex h-[170px] items-end gap-1.5">
            <USkeleton
              v-for="(height, i) in BARS"
              :key="i"
              class="flex-1"
              :style="{ height: `${height}px` }"
            />
          </div>
        </div>
      </div>
      <HomeSeeNowSkeleton />
    </div>
    <USkeleton class="h-[150px] w-full rounded-panel" />
    <div class="grid gap-8 wide:grid-cols-[minmax(0,1fr)_370px] wide:gap-14">
      <USkeleton class="h-[300px] rounded-panel" />
      <USkeleton class="h-[300px] rounded-panel" />
    </div>
  </div>
</template>
