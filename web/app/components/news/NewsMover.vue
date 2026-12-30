<script setup lang="ts">
import type { AssetClass } from '~/types/api'
import { assetPath } from '~/utils/assets'

/** Etiqueta do papel e a variação do dia, que abrem a página dele. `row` põe a variação ao lado. */
const props = defineProps<{ symbol: string, assetClass: AssetClass, pct: number, row?: boolean }>()
</script>

<template>
  <NuxtLink
    :to="assetPath('b3', props.symbol)"
    class="rounded-option font-semibold"
    :class="props.row ? 'flex min-h-11 items-center gap-2.5' : 'block text-center text-sm leading-[21px]'"
  >
    <ClassTag
      :asset-class="props.assetClass"
      :code="props.symbol"
      :class="props.row ? '' : 'block! h-[27px]! w-full min-w-0! leading-[27px]!'"
    />
    <ChangeValue :value="props.pct" />
  </NuxtLink>
</template>
