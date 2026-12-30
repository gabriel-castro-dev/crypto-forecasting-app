<script setup lang="ts">
/** Os dez casos da faixa: 1 abaixo, 8 dentro, 1 acima. São contagem, não preços prováveis. */
const props = defineProps<{ lower: string, upper: string }>()
</script>

<template>
  <div>
    <!-- As pontas ficam sobre as bordas da faixa: 1,4 e 5,0 de 6,4 partes. -->
    <div
      class="num relative h-6 text-[0.9375rem] font-semibold"
      aria-hidden="true"
    >
      <span class="absolute left-[21.875%] -translate-x-1/2 whitespace-nowrap">{{ props.lower }}</span>
      <span class="absolute left-[78.125%] -translate-x-1/2 whitespace-nowrap">{{ props.upper }}</span>
    </div>
    <div
      class="grid grid-cols-[1.4fr_3.6fr_1.4fr] text-center"
      role="img"
      aria-label="Em cada 10 casos, 1 termina abaixo da faixa, 8 dentro e 1 acima"
    >
      <div class="border-t border-line px-0.5 pt-3 pb-2.5 text-xs leading-[1.3] text-toned">
        <span class="mx-auto mb-2 block size-3 rounded-full border-2 border-(--ic-text-3)" />
        1 termina abaixo
      </div>
      <div class="border-x-2 border-t border-x-(--ic-band-edge) border-t-transparent bg-(--ic-band) px-0.5 pt-3 pb-2.5 text-[0.8125rem] leading-[1.3] font-[550]">
        <span class="mb-2 flex justify-center gap-1">
          <span
            v-for="i in 8"
            :key="i"
            class="size-3 rounded-full bg-(--ic-band-edge)"
          />
        </span>
        Em 8 de cada 10 casos, termina na faixa
      </div>
      <div class="border-t border-line px-0.5 pt-3 pb-2.5 text-xs leading-[1.3] text-toned">
        <span class="mx-auto mb-2 block size-3 rounded-full border-2 border-(--ic-text-3)" />
        1 termina acima
      </div>
    </div>
  </div>
</template>
