<script setup lang="ts">
import type { HoldingsView } from '~/composables/useHoldings'
import { copyLabel, staleLabel } from '~/utils/br-format'
import { formatPercent, toneOf } from '~/utils/format'
import { valueDates } from '~/utils/holdings'

/** O total de tudo, quanto rendeu desde a compra e de quando são os valores. */
const props = defineProps<{ holdings: HoldingsView }>()

const { rows, totals, summary, liveNote, source, missingFromTotal } = props.holdings
const behind = useMarketDelay()
/** Nada tem preço: R$ 0,00 seria mentira. */
const waitingPrices = computed(() => rows.value.length > 0 && rows.value.every(row => row.value === null))
const onlyExchange = computed(() => source.phase.value === 'ready' && !missingFromTotal.value && rows.value.length > 0 && rows.value.every(row => row.source.kind === 'exchange'))
const tone = computed(() => toneOf(totals.value.result))

const dates = computed(() => {
  const session = summary.value?.session_date ?? null
  const copy = source.copy.value
  if (copy) {
    const text = copyLabel(copy.dataDate, copy.seenAt)
    return { long: text, short: text }
  }
  if (liveNote.value) {
    const others = valueDates(rows.value.filter(row => row.source.kind !== 'exchange'), null)
    return { long: `${liveNote.value} ${others.long}`, short: `${liveNote.value} ${others.short}` }
  }
  const text = valueDates(rows.value, session)
  if (session && behind.value > 0) {
    const others = valueDates(rows.value.filter(row => row.source.kind !== 'exchange'), null)
    const stale = staleLabel(session, behind.value)
    return { long: `${stale} ${others.long}`, short: `${stale} ${others.short}` }
  }
  return text
})
</script>

<template>
  <section aria-label="Valor total">
    <div class="flex items-center gap-2">
      <p class="ic-value [&_.num]:[font-variant-numeric:normal]">
        <template v-if="waitingPrices">
          Sem preço ainda
        </template>
        <PriceFlash
          v-else
          :value="totals.value"
        >
          <MoneyValue
            :value="totals.value"
            personal
            :decimals="2"
          />
        </PriceFlash>
      </p>
      <HideValuesButton />
    </div>
    <p
      v-if="totals.result !== null"
      class="ic-lead mt-0.5"
    >
      <MoneyValue
        class="font-bold"
        :class="{ 'text-rise': tone === 'up', 'text-fall': tone === 'down' }"
        :value="totals.result"
        personal
        sign
        :decimals="2"
      />
      desde que você comprou<span
        v-if="totals.resultPct !== null"
        class="max-md:hidden"
      > ({{ formatPercent(totals.resultPct, 1) }})</span>.
    </p>
    <p
      class="ic-meta mt-0.5"
      :role="liveNote ? undefined : 'status'"
    >
      <span class="max-md:hidden">{{ dates.long }}</span>
      <span class="md:hidden">{{ dates.short }}</span>
      <template v-if="source.updateFailed.value">
        Não conseguimos atualizar.
        <button
          type="button"
          class="ic-link"
          @click="source.refresh()"
        >
          Tentar de novo
        </button>
      </template>
      <template v-else-if="source.copy.value">
        Atualizando…
      </template>
    </p>
    <PortfolioOnlyExchange v-if="onlyExchange" />
  </section>
</template>
