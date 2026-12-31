<template>
  <!-- Formato final da Carteira, para a tela não pular quando os dados chegam. -->
  <div aria-hidden="true">
    <div class="grid gap-3">
      <USkeleton class="h-12 w-3/4 max-w-[22.5rem] rounded-control md:h-16" />
      <USkeleton class="h-5 w-full max-w-[32.5rem]" />
      <USkeleton class="h-4 w-4/5 max-w-[25rem]" />
    </div>
    <div class="my-6 flex gap-2.5 overflow-hidden">
      <USkeleton
        v-for="width in ['w-28', 'w-30', 'w-25', 'w-18']"
        :key="width"
        class="h-11 shrink-0 rounded-control"
        :class="width"
      />
    </div>
    <div class="grid gap-2">
      <div
        v-for="rows in [4, 3, 2]"
        :key="rows"
        class="grid gap-x-5 gap-y-3 md:grid-cols-[15.5rem_minmax(0,1fr)]"
      >
        <USkeleton
          class="min-h-20 rounded-panel md:min-h-28"
          :style="{ height: `${rows * 3.5}rem`, maxHeight: '14rem' }"
        />
        <div class="grid content-start gap-[0.6875rem] md:py-[0.6875rem]">
          <USkeleton
            v-for="i in rows"
            :key="i"
            class="h-[2.125rem]"
          />
        </div>
      </div>
    </div>
  </div>
</template>
