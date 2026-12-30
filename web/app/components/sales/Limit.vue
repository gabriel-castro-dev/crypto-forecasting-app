<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { formatMoney } from '~/utils/br-format'
import { limitBar, limitRule, limitLabel, salesHeadline } from '~/utils/sales'

/** Quanto foi vendido no mês, contra o limite da regra. Nunca diz quanto falta para ele. */
const props = defineProps<{
  month: SalesMonth
  limit: number
  /** A pessoa tem outra carteira real, que esta conta não vê. */
  otherPortfolios: boolean
}>()

const { hidden } = useHiddenValues()
const bar = computed(() => limitBar(props.month.stock_sales, props.limit))
const anySale = computed(() => props.month.groups.some(group => group.sales_count > 0))
</script>

<template>
  <div>
    <p class="mt-2 text-[1.375rem] leading-[1.3] font-semibold tracking-[-0.01em]">
      <PersonalText :parts="salesHeadline(props.month)" />
    </p>
    <template v-if="props.month.stock_sales_count">
      <div
        v-if="!hidden"
        class="relative mt-3.5 h-3.5 overflow-hidden rounded-[4px] bg-surface-2"
        role="img"
        :aria-label="`Vendido ${formatMoney(props.month.stock_sales)}; limite da regra ${formatMoney(props.limit)}`"
      >
        <span
          class="block h-full bg-c1"
          :style="{ width: `${bar.sold}%` }"
        />
        <span
          v-if="bar.limit !== null"
          class="absolute inset-y-0 w-[3px] bg-(--ic-text)"
          :style="{ left: `${bar.limit}%` }"
        />
        <!-- Contorno por cima do preenchimento, para a barra ter fim visível. -->
        <span class="absolute inset-0 rounded-[4px] ring ring-strong ring-inset" />
      </div>
      <p class="mt-2 flex flex-wrap justify-between gap-x-4 gap-y-1 text-[0.9375rem]">
        <b class="font-semibold">{{ limitLabel(props.month) }}</b>
        <span class="text-toned">Limite da regra: {{ formatMoney(props.limit) }}</span>
      </p>
    </template>
    <template v-if="anySale">
      <p class="mt-3 max-w-[62ch] text-[0.9375rem] text-toned">
        {{ limitRule(props.limit) }}
      </p>
      <p class="ic-meta mt-2">
        {{ props.otherPortfolios
          ? 'Esta conta usa só esta carteira. O limite vale para a soma de todas.'
          : 'Vendas feitas fora desta carteira também contam para o limite.' }}
      </p>
    </template>
  </div>
</template>
