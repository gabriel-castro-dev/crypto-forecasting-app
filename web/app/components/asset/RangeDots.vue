<script setup lang="ts">
/**
 * Quantas vezes o preço termina na faixa. São contagem, não preços prováveis. Com o alvo, dez casos: 1
 * abaixo, 8 dentro, 1 acima. Com o acerto medido, quatro: 3 dentro e 1 fora, de qualquer lado.
 */
const props = defineProps<{ inside: number, total: number, isMeasured: boolean }>()

const label = computed(() => (props.isMeasured
  ? `Nos testes com o passado, de cada ${props.total} vezes, cerca de ${props.inside} terminaram dentro da faixa e ${props.total - props.inside} fora`
  : `Em cada ${props.total} vezes, 1 termina abaixo da faixa, ${props.inside} dentro e 1 acima`))
</script>

<template>
  <div
    class="grid gap-x-1.5 text-center text-xs leading-[1.2]"
    :class="props.isMeasured ? 'grid-cols-[minmax(0,1fr)_4.75rem]' : 'grid-cols-[3.875rem_minmax(0,1fr)_3.875rem]'"
    role="img"
    :aria-label="label"
  >
    <div v-if="!props.isMeasured">
      <span class="mx-auto mt-3 mb-2.5 block size-[0.8125rem] rounded-full border-2 border-(--ic-text)" />
      1 termina abaixo
    </div>
    <div class="rounded-control bg-sun px-1.5 pb-2.5 font-semibold text-on-sun">
      <span class="mt-3 mb-2.5 flex justify-center gap-1.5 max-[359px]:gap-0.5">
        <span
          v-for="i in props.inside"
          :key="i"
          class="size-[0.8125rem] rounded-full bg-(--ic-on-sun)"
        />
      </span>
      <template v-if="props.isMeasured">
        Nos testes com o passado, terminou na faixa em cerca de {{ props.inside }} de cada {{ props.total }} vezes
      </template>
      <template v-else>
        Em {{ props.inside }} de cada {{ props.total }} vezes, termina na faixa
      </template>
    </div>
    <div>
      <span class="mx-auto mt-3 mb-2.5 block size-[0.8125rem] rounded-full border-2 border-(--ic-text)" />
      {{ props.isMeasured ? '1 terminou fora' : '1 termina acima' }}
    </div>
  </div>
</template>
