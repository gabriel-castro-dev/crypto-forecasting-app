<script setup lang="ts">
/** Os dez casos da faixa: 1 abaixo, 8 dentro, 1 acima. São contagem, não preços prováveis. */
</script>

<template>
  <div
    class="grid grid-cols-[62px_minmax(0,1fr)_62px] text-center text-xs leading-[1.2]"
    role="img"
    aria-label="Em cada 10 vezes, 1 termina abaixo da faixa, 8 dentro e 1 acima"
  >
    <div>
      <span class="mx-auto mt-3 mb-2.5 block size-[13px] rounded-full border-2 border-(--ic-text)" />
      1 termina abaixo
    </div>
    <div class="rounded-control bg-sun px-1.5 pb-2.5 font-semibold text-on-sun">
      <span class="mt-3 mb-2.5 flex justify-center gap-1.5 max-[359px]:gap-0.5">
        <span
          v-for="i in 8"
          :key="i"
          class="size-[13px] rounded-full bg-(--ic-on-sun)"
        />
      </span>
      Em 8 de cada 10 vezes, termina na faixa
    </div>
    <div>
      <span class="mx-auto mt-3 mb-2.5 block size-[13px] rounded-full border-2 border-(--ic-text)" />
      1 termina acima
    </div>
  </div>
</template>
