<script setup lang="ts">
import { classFill, type WealthClass } from '~/utils/asset-class'

/** Etiqueta de uma linha com o código do papel, na cor da classe. */
const props = defineProps<{ assetClass: WealthClass, code: string }>()
</script>

<template>
  <span
    class="inline-block h-[1.5625rem] min-w-[4.375rem] rounded-option px-1.5 text-center text-[0.90625rem] leading-[1.5625rem] font-semibold whitespace-nowrap"
    :class="classFill(props.assetClass)"
    translate="no"
  >{{ props.code }}</span>
</template>
