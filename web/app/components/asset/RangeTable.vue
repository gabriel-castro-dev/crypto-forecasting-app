<script setup lang="ts">
import type { Market } from '~/types/api'
import { formatDay, formatMoney, formatShare, type Currency } from '~/utils/br-format'
import type { PriceRange } from '~/utils/price-range'

/** Previsão em números, no modo avançado. */
const props = defineProps<{ ranges: readonly PriceRange[], market: Market, currency: Currency }>()

const hasVolatility = computed(() => props.ranges.some(range => range.volatility !== null))
const term = (sessions: number) => (props.market === 'crypto' ? `${sessions} ${sessions === 1 ? 'dia' : 'dias'}` : `${sessions} pregões`)
const first = computed(() => props.ranges[0])
</script>

<template>
  <section>
    <h2 class="ic-h2 mb-3">
      Previsão em números
    </h2>
    <div
      class="ic-panel overflow-x-auto"
      role="region"
      aria-label="Previsão em números"
      tabindex="0"
    >
      <table class="ic-table">
        <thead>
          <tr>
            <th data-left>
              Prazo
            </th>
            <th>10%</th>
            <th>Mediana</th>
            <th>90%</th>
            <th v-if="hasVolatility">
              Volatilidade
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="range in props.ranges"
            :key="range.sessions"
          >
            <td data-left>
              {{ term(range.sessions) }}
            </td>
            <td>{{ formatMoney(range.lower, { currency: props.currency }) }}</td>
            <td>{{ formatMoney(range.median, { currency: props.currency }) }}</td>
            <td>{{ formatMoney(range.upper, { currency: props.currency }) }}</td>
            <td v-if="hasVolatility">
              {{ formatShare(range.volatility) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p
      v-if="first"
      class="ic-meta mt-2 break-words"
    >
      {{ first.isHistorical ? 'Faixa histórica, sem modelo aprovado.' : 'Faixa de modelo.' }} Fechamento de {{ formatDay(first.referenceDate) }}, versão {{ first.modelVersion }}.
    </p>
  </section>
</template>
