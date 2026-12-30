<script setup lang="ts">
import { classFill, type WealthClass } from '~/utils/asset-class'

/** Etiqueta de uma linha com o código do papel, na cor da classe. */
const props = defineProps<{ assetClass: WealthClass, code: string }>()
</script>

<template>
  <span
    class="inline-block h-[25px] min-w-[70px] rounded-option px-1.5 text-center text-[0.90625rem] leading-[25px] font-semibold whitespace-nowrap"
    :class="classFill(props.assetClass)"
    translate="no"
  >{{ props.code }}</span>
</template>
