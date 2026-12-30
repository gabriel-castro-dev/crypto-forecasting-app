<script setup lang="ts">
import { rem } from '~/utils/scale'

/** Formato final do Início, para a tela não pular quando os dados chegam. */
const BARS = [102, 37, 133, 78, 156, 68, 170, 24, 119, 165, 44, 161]
</script>

<template>
  <div
    class="grid gap-8 md:gap-11"
    aria-hidden="true"
  >
    <div class="grid gap-8 wide:grid-cols-[minmax(0,1.75fr)_minmax(18.75rem,1fr)] desk:grid-cols-[48.5rem_minmax(0,1fr)] big:grid-cols-[minmax(0,776fr)_minmax(0,428fr)] wide:gap-[3.25rem]">
      <div>
        <USkeleton class="mt-3 h-12 w-60 md:h-16 md:w-90" />
        <USkeleton class="mt-3 h-5 w-full max-w-[32.5rem]" />
        <USkeleton class="mt-2 h-4 w-4/5 max-w-[25rem]" />
        <div class="mt-8 max-wide:hidden">
          <USkeleton class="h-[1.625rem] w-[18.75rem]" />
          <div class="mt-5 flex h-[10.625rem] items-end gap-1.5">
            <USkeleton
              v-for="(height, i) in BARS"
              :key="i"
              class="flex-1"
              :style="{ height: rem(height) }"
            />
          </div>
        </div>
      </div>
      <HomeSeeNowSkeleton />
    </div>
    <USkeleton class="h-[9.375rem] w-full rounded-panel" />
    <div class="grid gap-8 wide:grid-cols-[minmax(0,1fr)_23.125rem] wide:gap-14 big:grid-cols-[minmax(0,776fr)_minmax(0,428fr)] big:gap-[3.25rem]">
      <USkeleton class="h-[18.75rem] rounded-panel" />
      <USkeleton class="h-[18.75rem] rounded-panel" />
    </div>
  </div>
</template>
