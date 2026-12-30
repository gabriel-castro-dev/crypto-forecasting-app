<script setup lang="ts">
import type { Summary } from '~/types/portfolio'
import { assetPath } from '~/utils/assets'
import { decimalsOf } from '~/utils/br-number'
import { chartColorVar } from '~/utils/chart-colors'
import { formatShare } from '~/utils/br-format'
import { classWeights, sortPositions, type PositionSort } from '~/utils/portfolio'

/** Aba Posições: divisão por tipo e os ativos, em tabela ou, no celular, em lista. */
const props = defineProps<{ summary: Summary }>()

// `wide`: some entre 768 e 1099 px.
const COLUMNS: readonly { key: PositionSort, label: string, wide?: boolean }[] = [
  { key: 'symbol', label: 'Ativo' },
  { key: 'quantity', label: 'Quantidade' },
  { key: 'average_price', label: 'Preço médio', wide: true },
  { key: 'price', label: 'Preço atual' },
  { key: 'day_change_pct', label: 'No dia', wide: true },
  { key: 'value', label: 'Valor' },
  { key: 'result_pct', label: 'Resultado' },
  { key: 'weight_pct', label: 'Peso' },
]

const sort = reactive({ by: 'value' as PositionSort, descending: true })
function sortBy(key: PositionSort) {
  sort.descending = sort.by === key ? !sort.descending : key !== 'symbol'
  sort.by = key
}

const classes = computed(() => classWeights(props.summary.positions))
const rows = computed(() => sortPositions(props.summary.positions, sort.by, sort.descending))
const byValue = computed(() => sortPositions(props.summary.positions, 'value', true))
const heaviest = computed(() => Math.max(...props.summary.positions.map(p => p.weight_pct ?? 0), 1))
const missingHistory = computed(() => props.summary.positions.filter(p => p.has_missing_history).map(p => p.symbol).join(', '))
</script>

<template>
  <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
    <section v-if="classes.length">
      <h2 class="sr-only">
        Divisão por tipo
      </h2>
      <div
        class="mb-2.5 flex h-3.5 gap-0.5"
        aria-hidden="true"
      >
        <span
          v-for="item in classes"
          :key="item.key"
          class="rounded-[3px]"
          :style="{ flex: item.weight, background: chartColorVar(item.color) }"
        />
      </div>
      <ul class="flex flex-wrap gap-x-5 gap-y-1.5 text-sm text-toned">
        <li
          v-for="item in classes"
          :key="item.key"
          class="flex items-center gap-2"
        >
          <span
            class="size-3 rounded-[3px]"
            :style="{ background: chartColorVar(item.color) }"
            aria-hidden="true"
          />
          {{ item.label }} <b class="num text-default">{{ formatShare(item.weight) }}</b>
        </li>
      </ul>
    </section>

    <section>
      <h2 class="sr-only">
        Seus ativos
      </h2>

      <div class="ic-panel hidden overflow-hidden md:block">
        <table class="w-full text-[0.9375rem]">
          <thead class="bg-surface-2 text-[0.8125rem] text-toned">
            <tr>
              <th
                v-for="column in COLUMNS"
                :key="column.key"
                scope="col"
                class="px-2 font-medium first:pl-5 last:pr-5"
                :class="[column.key === 'symbol' ? 'text-left' : 'text-right', column.wide ? 'hidden wide:table-cell' : '']"
                :aria-sort="sort.by === column.key ? (sort.descending ? 'descending' : 'ascending') : undefined"
              >
                <button
                  type="button"
                  class="inline-flex min-h-11 items-center gap-1 whitespace-nowrap hover:text-default"
                  @click="sortBy(column.key)"
                >
                  {{ column.label }}
                  <UIcon
                    v-if="sort.by === column.key"
                    :name="sort.descending ? 'i-lucide-arrow-down' : 'i-lucide-arrow-up'"
                    class="size-3.5"
                    aria-hidden="true"
                  />
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in rows"
              :key="row.symbol"
              class="border-t border-line text-right *:px-2 *:py-3 first:border-t-0 *:first:pl-5 *:last:pr-5"
            >
              <th
                scope="row"
                class="max-w-[220px] text-left font-normal"
              >
                <NuxtLink
                  :to="assetPath(row.market, row.symbol)"
                  class="font-semibold hover:underline"
                  translate="no"
                >
                  {{ row.symbol }}
                </NuxtLink>
                <span class="block truncate text-[0.8125rem] text-toned">{{ row.name }}</span>
              </th>
              <td>
                <PersonalNumber
                  :value="row.quantity"
                  :decimals="decimalsOf(row.quantity)"
                />
              </td>
              <td class="hidden wide:table-cell">
                <MoneyValue
                  :value="row.average_price"
                  personal
                />
              </td>
              <td>
                <PriceFlash :value="row.price">
                  <MoneyValue :value="row.price" />
                </PriceFlash>
              </td>
              <td class="hidden wide:table-cell">
                <ChangeValue :value="row.day_change_pct" />
              </td>
              <td class="font-semibold">
                <MoneyValue
                  :value="row.value"
                  personal
                  :decimals="2"
                />
              </td>
              <td>
                <ChangeValue
                  :value="row.result_pct"
                  :decimals="1"
                />
              </td>
              <td class="whitespace-nowrap">
                <span
                  v-if="row.weight_pct != null"
                  class="mr-2 inline-block h-1.5 w-14 rounded-full bg-surface-2 align-middle max-wide:hidden"
                  aria-hidden="true"
                >
                  <span
                    class="block h-full rounded-full bg-(--ic-text-2)"
                    :style="{ width: `${row.weight_pct / heaviest * 100}%` }"
                  />
                </span>
                <span class="num">{{ formatShare(row.weight_pct) }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="ic-meta mt-3 max-md:hidden">
        Resultado: preço atual contra o seu preço médio, sem contar proventos.
      </p>

      <div class="md:hidden">
        <p class="mb-2.5 text-[0.9375rem] text-toned">
          Resultado desde a compra, sem proventos
        </p>
        <div class="ic-panel">
          <NuxtLink
            v-for="row in byValue"
            :key="row.symbol"
            :to="assetPath(row.market, row.symbol)"
            class="grid grid-cols-[minmax(0,1fr)_auto] gap-3 border-t border-line px-4 py-3.5 -outline-offset-2! first:rounded-t-[15px] first:border-t-0 last:rounded-b-[15px] hover:bg-surface-2"
          >
            <span class="min-w-0">
              <span
                class="block font-semibold"
                translate="no"
              >{{ row.symbol }}</span>
              <span class="text-sm text-toned">
                <PersonalNumber
                  :value="row.quantity"
                  :decimals="decimalsOf(row.quantity)"
                /> × <PriceFlash :value="row.price"><MoneyValue :value="row.price" /></PriceFlash>
              </span>
            </span>
            <span class="grid justify-items-end">
              <MoneyValue
                class="font-semibold"
                :value="row.value"
                personal
                :decimals="2"
              />
              <ChangeValue
                :value="row.result_pct"
                :decimals="1"
              />
            </span>
          </NuxtLink>
        </div>
      </div>

      <p
        v-if="missingHistory"
        class="mt-3 max-w-[70ch] text-[0.9375rem] text-toned"
      >
        Falta história em {{ missingHistory }}: há vendas maiores que as compras que conhecemos.
        <NuxtLink
          to="/carteira/importar"
          class="ic-link"
        >Importe um período maior</NuxtLink> para o resultado ficar certo.
      </p>
    </section>

    <PortfolioSalesLink v-if="props.summary.has_sales" />
  </div>
</template>
