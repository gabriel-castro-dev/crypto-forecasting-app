<script setup lang="ts">
import type { ApiData } from '~/composables/useApiData'
import type { Market } from '~/types/api'
import { formatDay, formatMoney, type Currency } from '~/utils/br-format'
import { hitRateText, pickRange, rangeNote, rangeSentence, rangeTitle, termLabel, type PriceRange } from '~/utils/price-range'

/** Faixa provável: frase, dez casos e o acerto daquele prazo (Design.md, seção 7). */
const props = defineProps<{
  source: ApiData<PriceRange[]>
  market: Market
  currency: Currency
  /** Data do preço na tela; a faixa avisa quando partiu de outra. */
  tradeDate?: string | null
}>()

/** Prazo escolhido, em sessões. Também muda o gráfico. */
const sessions = defineModel<number | null>({ required: true })

const range = computed(() => pickRange(props.source.data.value, sessions.value, props.market))
const options = computed(() => (props.source.data.value ?? []).map(item => ({
  value: String(item.sessions),
  label: termLabel(item.sessions, props.market),
})))
const choice = computed({
  get: () => String(range.value?.sessions ?? ''),
  set: (value) => {
    sessions.value = Number(value)
  },
})

const help = computed(() => {
  const meaning = range.value?.isHistorical
    ? 'Onde o preço terminou, em 8 de cada 10 casos, em prazos iguais no passado.'
    : 'Onde o preço deve estar no fim do prazo, em 8 de cada 10 casos, segundo nosso modelo.'
  return props.market === 'b3' ? `${meaning} Conta também os proventos do período.` : meaning
})

const scorecard = props.market === 'b3' ? useScorecard() : null
const hitRate = computed(() => (scorecard && range.value ? hitRateText(scorecard.data.value, range.value.sessions) : null))
</script>

<template>
  <section class="ic-panel p-4 md:p-5">
    <div class="mb-3 flex min-h-8 items-center justify-between gap-3">
      <h2 class="ic-h2">
        {{ rangeTitle(range) }}
      </h2>
      <HelpTip
        v-if="range"
        :term="rangeTitle(range).toLowerCase()"
        :text="help"
      />
    </div>
    <DataState
      :source="props.source"
      loading-label="Carregando a faixa…"
      error-title="Não conseguimos carregar a faixa"
      unavailable-title="A faixa de preço ainda não está disponível"
    >
      <template #skeleton>
        <div class="grid gap-4">
          <USkeleton class="h-11 w-full" />
          <USkeleton class="h-13 w-5/6" />
          <USkeleton class="h-24 w-full" />
        </div>
      </template>
      <template #default>
        <div
          v-if="range"
          class="grid gap-4"
        >
          <SegmentedControl
            v-model="choice"
            :options="options"
            label="Prazo da faixa"
            block
          />
          <p
            class="text-xl leading-[1.3] font-semibold"
            aria-live="polite"
          >
            {{ rangeSentence(range, props.market, props.currency) }}
          </p>
          <AssetRangeDots
            :lower="formatMoney(range.lower, { currency: props.currency })"
            :upper="formatMoney(range.upper, { currency: props.currency })"
          />
          <div class="grid gap-2 text-[0.9375rem] text-toned">
            <p>{{ rangeNote(range, props.market) }}</p>
            <p v-if="hitRate">
              <NuxtLink
                v-if="hitRate.conclusive"
                to="/placar"
                class="ic-link"
              >{{ hitRate.text }}</NuxtLink>
              <template v-else>
                {{ hitRate.text }}
                <NuxtLink
                  to="/placar"
                  class="ic-link"
                >Ver o placar</NuxtLink>
              </template>
            </p>
            <p v-if="props.tradeDate && range.referenceDate !== props.tradeDate">
              Calculada com o fechamento de {{ formatDay(range.referenceDate) }}.
            </p>
          </div>
        </div>
      </template>
      <template #missing>
        <p class="py-2 text-toned">
          Ainda não há histórico suficiente para uma faixa.
        </p>
      </template>
    </DataState>
  </section>
</template>
