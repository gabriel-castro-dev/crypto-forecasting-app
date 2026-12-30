<script setup lang="ts">
import type { ImportLine } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { decimalsOf, formatUnits } from '~/utils/br-number'
import { transactionLabel } from '~/utils/portfolio'

/** O que vai entrar, do mais novo para o mais antigo. Começa com 5 linhas; as parecidas com uma ordem já executada têm aviso. */
const props = defineProps<{ lines: ImportLine[] }>()
const START = 5
const all = ref(false)
// Linha que pode estar repetida aparece sempre: é a pessoa que decide.
const shown = computed(() => (all.value ? props.lines : props.lines.filter((line, i) => i < START || line.possible_duplicate_of)))
const fixDate = (line: ImportLine) => ({ path: '/carteira/lancar', query: { market: 'b3', symbol: line.symbol } })
const unitPrice = (line: ImportLine) => line.price ?? (line.amount != null ? line.amount / line.quantity : null)
/** Provento por unidade costuma ter mais de duas casas; preço de compra, não. */
const unitPriceDecimals = (line: ImportLine) => Math.min(4, decimalsOf(unitPrice(line) ?? 0, 2))
</script>

<template>
  <div>
    <div class="ic-panel hidden overflow-hidden md:block">
      <table class="w-full text-[0.9375rem]">
        <thead class="bg-surface-2 text-left text-[0.8125rem] text-toned">
          <tr class="*:px-5 *:py-2.5 *:font-medium">
            <th scope="col">
              Data
            </th>
            <th scope="col">
              Tipo
            </th>
            <th scope="col">
              Ativo
            </th>
            <th
              scope="col"
              class="text-right"
            >
              Quantidade
            </th>
            <th
              scope="col"
              class="text-right"
            >
              Valor por unidade
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(line, i) in shown"
            :key="i"
            class="border-t border-line *:px-5 *:py-3 first:border-t-0"
          >
            <td class="num">
              {{ formatDay(line.trade_date) }}
            </td>
            <td>
              {{ transactionLabel(line.kind) }}
              <span
                v-if="line.possible_duplicate_of"
                class="block text-sm text-toned"
              >Parece a ordem que você executou em {{ formatDay(line.possible_duplicate_of) }}. <NuxtLink
                :to="fixDate(line)"
                class="ic-link"
              >Corrigir a data dela</NuxtLink></span>
            </td>
            <td
              class="font-semibold"
              translate="no"
            >
              {{ line.symbol }}
            </td>
            <td class="num text-right">
              {{ formatUnits(line.quantity) }}
            </td>
            <td class="text-right">
              <MoneyValue
                :value="unitPrice(line)"
                :decimals="unitPriceDecimals(line)"
              />
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <ul class="ic-panel md:hidden">
      <li
        v-for="(line, i) in shown"
        :key="i"
        class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-t border-line px-4 py-3 first:border-t-0"
      >
        <span>
          <span class="block font-[550]">{{ transactionLabel(line.kind) }} · {{ line.symbol }}</span>
          <span class="text-sm text-toned">{{ formatDay(line.trade_date) }}</span>
          <span
            v-if="line.possible_duplicate_of"
            class="block text-sm text-toned"
          >Parece a ordem que você executou em {{ formatDay(line.possible_duplicate_of) }}. <NuxtLink
            :to="fixDate(line)"
            class="ic-link"
          >Corrigir a data dela</NuxtLink></span>
        </span>
        <span class="num text-right text-[0.9375rem]">{{ formatUnits(line.quantity) }} × <MoneyValue
          :value="unitPrice(line)"
          :decimals="unitPriceDecimals(line)"
        /></span>
      </li>
    </ul>
    <UButton
      v-if="all || props.lines.length > shown.length"
      variant="ghost"
      class="mt-1 -ml-2.5"
      :aria-expanded="all"
      :label="all ? 'Mostrar menos' : `Mostrar os ${props.lines.length}`"
      @click="all = !all"
    />
  </div>
</template>
