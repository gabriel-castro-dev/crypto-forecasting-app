<script setup lang="ts">
import type { WealthClass } from '~/utils/asset-class'
import { halfWidths } from '~/utils/bars'
import { formatPercent } from '~/utils/format'

/** Quanto cada papel somou ou tirou, em reais: barra para a direita é alta, para a esquerda é queda. */
const props = defineProps<{
  items: readonly { symbol: string, assetClass: WealthClass, value: number, pct?: number | null }[]
}>()

const widths = computed(() => halfWidths(props.items.map(item => item.value)))
</script>

<template>
  <ul class="grid grid-cols-[minmax(66px,max-content)_minmax(40px,1fr)_minmax(62px,max-content)_minmax(58px,max-content)] gap-x-2 desk:grid-cols-[minmax(70px,max-content)_minmax(40px,1fr)_minmax(70px,max-content)_minmax(62px,max-content)] desk:gap-x-2.5">
    <li
      v-for="(item, i) in props.items"
      :key="item.symbol"
      class="col-span-full grid h-[33px] grid-cols-subgrid items-center"
    >
      <ClassTag
        class="max-desk:min-w-[66px]"
        :asset-class="item.assetClass"
        :code="item.symbol"
      />
      <span
        class="relative h-full bg-[linear-gradient(var(--ic-border),var(--ic-border))] bg-[length:2px_100%] bg-center bg-no-repeat"
        aria-hidden="true"
      >
        <span
          class="absolute top-[7px] h-[19px]"
          :class="item.value < 0 ? 'right-1/2 rounded-l-option bg-fall-bar' : 'left-1/2 rounded-r-option bg-rise-bar'"
          :style="{ width: `${widths[i]}%` }"
        />
      </span>
      <MoneyValue
        class="text-right font-semibold"
        :class="item.value < 0 ? 'text-fall' : item.value > 0 ? 'text-rise' : ''"
        :value="item.value"
        plain
        personal
        sign
        :decimals="2"
      />
      <span class="num text-right text-sm text-toned">{{ item.pct == null ? '' : formatPercent(item.pct) }}</span>
    </li>
  </ul>
</template>
