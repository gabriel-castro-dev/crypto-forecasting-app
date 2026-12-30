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
    <p class="mt-2 text-[1.375rem] leading-[1.25] font-bold md:text-[1.625rem]">
      <PersonalText :parts="salesHeadline(props.month)" />
    </p>
    <slot />
    <template v-if="props.month.stock_sales_count">
      <div
        v-if="!hidden"
        class="relative mt-3 h-[1.1875rem] overflow-hidden rounded-option bg-surface-2"
        role="img"
        :aria-label="`Vendido ${formatMoney(props.month.stock_sales)}; limite da regra ${formatMoney(props.limit)}`"
      >
        <span
          class="block h-full bg-(--ic-line)"
          :style="{ width: `${bar.sold}%` }"
        />
        <span
          v-if="bar.limit !== null"
          class="absolute inset-y-0 w-[0.1875rem] bg-(--ic-text)"
          :style="{ left: `${bar.limit}%` }"
        />
        <!-- Contorno por cima do preenchimento, para a barra ter fim visível. -->
        <span class="absolute inset-0 rounded-option ring-2 ring-strong ring-inset" />
      </div>
      <p class="mt-2 flex flex-wrap justify-between gap-x-4 gap-y-1">
        <b class="font-semibold">{{ limitLabel(props.month) }}</b>
        <span class="text-toned">Limite da regra: {{ formatMoney(props.limit) }}</span>
      </p>
    </template>
    <template v-if="anySale">
      <p class="ic-meta mt-3 max-w-[70ch]">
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
