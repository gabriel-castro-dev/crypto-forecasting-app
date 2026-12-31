<script setup lang="ts">
import type { Wealth } from '~/types/portfolio'
import { wealthChartTitle, pastMonths, pointRows, pointTitle, projectionNote, wealthRanges } from '~/utils/wealth-chart'

/** Como a carteira chegou até aqui e, se der para estimar, para onde pode ir. */
const props = defineProps<{ wealth: Wealth, isMobile: boolean }>()

const { hidden } = useHiddenValues()
const months = computed(() => pastMonths(props.wealth, props.isMobile ? 6 : 12))
const ranges = computed(() => wealthRanges(props.wealth.projections))
/** Posição informada sem a compra não é dinheiro que a pessoa colocou agora. */
const investedName = computed(() => (months.value.some(month => month.has_informed_positions) ? 'O que entrou na carteira' : 'O que você colocou'))

const showTable = ref(false)
const past = computed(() => [...months.value].reverse().map(month => ({ title: pointTitle({ month, range: null }), cells: pointRows({ month, range: null }, hidden.value) })))
const future = computed(() => ranges.value.map(range => ({ title: pointTitle({ month: null, range }), cells: pointRows({ month: null, range }, hidden.value, ranges.value) })))
const pastColumns = computed(() => (hidden.value ? ['Rendeu no mês'] : ['O que você tem', investedName.value]))
</script>

<template>
  <!-- Um ponto só, sem faixa, não diz nada que o total já não tenha dito. -->
  <section
    v-if="months.length > 1 || (months.length && ranges.length)"
    aria-labelledby="para-onde"
    class="min-w-0"
  >
    <h2
      id="para-onde"
      class="ic-h2"
    >
      {{ wealthChartTitle(ranges) }}
    </h2>
    <ul class="mt-1.5 mb-2 flex flex-wrap gap-x-5 gap-y-1 text-sm">
      <li
        v-if="months.length > 1"
        class="flex items-center gap-[0.4375rem]"
      >
        <span class="h-[0.1875rem] w-[1.125rem] rounded-sm bg-(--ic-line)" />O que você tem
      </li>
      <li
        v-if="months.length > 1"
        class="flex items-center gap-[0.4375rem]"
      >
        <span class="h-0.5 w-[1.125rem] rounded-sm bg-(--ic-line-2)" />{{ investedName }}
      </li>
      <li
        v-if="ranges.length"
        class="flex items-center gap-[0.4375rem]"
      >
        <span class="h-3 w-[1.125rem] rounded-[3px] bg-sun" />Faixa provável
      </li>
    </ul>

    <HomeProjectionChart
      :months="months"
      :ranges="ranges"
    />
    <p class="ic-meta mt-3.5 max-w-[96ch] text-pretty">
      {{ projectionNote(props.wealth, hidden) }}
    </p>
    <UButton
      variant="ghost"
      class="mt-1 -ml-2.5"
      :label="showTable ? 'Esconder a tabela' : 'Ver como tabela'"
      :aria-expanded="showTable"
      @click="showTable = !showTable"
    />
    <div
      v-if="showTable"
      class="grid gap-5"
    >
      <div
        class="overflow-x-auto"
        role="region"
        aria-label="Sua carteira em tabela"
        tabindex="0"
      >
        <table class="ic-table">
          <caption class="sr-only">
            Valor da carteira no fim de cada mês
          </caption>
          <thead>
            <tr>
              <th
                scope="col"
                data-left
              >
                Data
              </th>
              <th
                v-for="name in pastColumns"
                :key="name"
                scope="col"
              >
                {{ name }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in past"
              :key="row.title"
            >
              <td data-left>
                {{ row.title }}
              </td>
              <td
                v-for="cell in row.cells"
                :key="cell.key"
              >
                {{ cell.text }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div
        v-if="future.length"
        class="overflow-x-auto"
        role="region"
        aria-label="Faixa provável em tabela"
        tabindex="0"
      >
        <table class="ic-table">
          <caption class="sr-only">
            Faixa provável, em estimativa
          </caption>
          <thead>
            <tr>
              <th
                scope="col"
                data-left
              >
                Prazo
              </th>
              <th
                v-for="cell in future[0]!.cells"
                :key="cell.key"
                scope="col"
              >
                {{ cell.name }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in future"
              :key="row.title"
            >
              <td data-left>
                {{ row.title }}
              </td>
              <td
                v-for="cell in row.cells"
                :key="cell.key"
              >
                {{ cell.text }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>
