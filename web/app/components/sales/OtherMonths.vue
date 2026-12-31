<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { MONTHS_SHORT } from '~/utils/portfolio'
import { limitLabel, monthTitle, resultRows } from '~/utils/sales'

/** Os outros meses do ano com venda. Tocar troca o mês da tela. */
const props = defineProps<{ year: number, months: readonly SalesMonth[] }>()
const emit = defineEmits<{ choose: [month: string] }>()

const items = computed(() => props.months.map(month => ({
  key: month.month,
  title: monthTitle(month.month).split(' ')[0] ?? '',
  tile: MONTHS_SHORT[Number(month.month.slice(5, 7)) - 1] ?? '',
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
    <ul>
      <li
        v-for="item in items"
        :key="item.key"
        class="border-t border-line first:border-t-0"
      >
        <button
          type="button"
          class="grid w-full grid-cols-[3.875rem_minmax(0,1fr)] items-center gap-3.5 rounded-control py-[0.6875rem] text-left transition-colors duration-160 hover:bg-surface-2"
          @click="emit('choose', item.key)"
        >
          <ClassTile :code="item.tile" />
          <span class="text-toned">
            <span class="ic-h3 block text-default">{{ item.title }}</span>
            <span
              v-for="row in item.rows"
              :key="row.key"
              class="flex flex-wrap items-baseline justify-between gap-x-3"
            >
              <span>
                {{ row.label }}: <MoneyValue
                  :value="row.sales"
                  :decimals="2"
                  personal
                />{{ row.limit ? `. ${row.limit}` : '' }}
              </span>
              <span v-if="row.result === null">Não calculado</span>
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
              class="block text-sm"
            >Conta parcial</span>
          </span>
        </button>
      </li>
    </ul>
  </section>
</template>
