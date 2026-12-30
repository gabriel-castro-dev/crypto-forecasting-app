<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { limitLabel, monthTitle, resultRows } from '~/utils/sales'

/** Os outros meses do ano com venda. Tocar troca o mês da tela. */
const props = defineProps<{ year: number, months: readonly SalesMonth[] }>()
const emit = defineEmits<{ choose: [month: string] }>()

const items = computed(() => props.months.map(month => ({
  key: month.month,
  title: monthTitle(month.month).split(' ')[0],
  // Cada conta com o próprio resultado: somar esconderia que uma não abate a outra.
  rows: resultRows(month).map(row => ({
    ...row,
    limit: row.key === 'stock' ? limitLabel(month) : row.key === 'common' ? `${limitLabel(month)} em ações` : '',
  })),
  partial: !month.is_complete,
})))
const { hidden } = useHiddenValues()
const tone = (result: number | null) => (hidden.value || !result ? '' : result > 0 ? 'text-rise' : 'text-fall')
</script>

<template>
  <section>
    <h2 class="ic-h2 mb-3">
      Outros meses de {{ props.year }}
    </h2>
    <div class="ic-panel">
      <button
        v-for="item in items"
        :key="item.key"
        type="button"
        class="block w-full border-t border-line px-4 py-3.5 text-left -outline-offset-2! first:rounded-t-[13px] first:border-t-0 last:rounded-b-[13px] hover:bg-surface-2 md:px-5"
        @click="emit('choose', item.key)"
      >
        <span class="block font-semibold">{{ item.title }}</span>
        <span
          v-for="row in item.rows"
          :key="row.key"
          class="flex items-baseline justify-between gap-3"
        >
          <span class="text-sm text-toned">
            {{ row.label }}: <MoneyValue
              :value="row.sales"
              :decimals="2"
              personal
            /><template v-if="row.limit"> · {{ row.limit }}</template>
          </span>
          <span
            v-if="row.result === null"
            class="text-sm whitespace-nowrap text-toned"
          >Não calculado</span>
          <MoneyValue
            v-else
            class="font-semibold"
            :class="tone(row.result)"
            :value="row.result"
            :decimals="2"
            sign
            personal
          />
        </span>
        <span
          v-if="item.partial"
          class="block text-sm text-toned"
        >Conta parcial</span>
      </button>
    </div>
  </section>
</template>
