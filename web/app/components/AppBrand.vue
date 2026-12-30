<script setup lang="ts">
/** Logo. As duas versões estão no HTML e o tema escolhe pelo CSS, para não piscar. */
const props = withDefaults(defineProps<{
  /** Só o símbolo, para espaço quadrado. */
  symbol?: boolean
  /** Fundo sempre petróleo: usa a versão escura nos dois temas. */
  onBrand?: boolean
}>(), { symbol: false, onBrand: false })

const file = computed(() => (props.symbol ? 'simbolo' : 'horizontal'))
</script>

<template>
  <span class="block">
    <img
      v-if="!props.onBrand"
      :src="`/brand/${file}-claro.svg`"
      alt="Investclaro"
      class="block h-full w-auto dark:hidden"
    >
    <img
      :src="`/brand/${file}-escuro.svg`"
      alt="Investclaro"
      class="h-full w-auto"
      :class="props.onBrand ? 'block' : 'hidden dark:block'"
    >
  </span>
</template>
