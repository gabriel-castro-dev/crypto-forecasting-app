<script setup lang="ts">
import type { ApiData } from '~/composables/useApiData'
import type { Market } from '~/types/api'
import { formatDay, type Currency } from '~/utils/br-format'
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
  <section class="ic-block p-4 md:px-[22px] md:py-5">
    <div class="mb-2.5 flex items-center gap-1">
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
          <USkeleton class="h-13 w-full bg-surface-2-hover" />
          <USkeleton class="h-13 w-5/6 bg-surface-2-hover" />
          <USkeleton class="h-20 w-full bg-surface-2-hover" />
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
            class="text-[1.3125rem] leading-tight font-bold text-balance"
            aria-live="polite"
          >
            {{ rangeSentence(range, props.market, props.currency) }}
          </p>
          <AssetRangeDots />
          <div class="ic-meta grid gap-2">
            <p>
              {{ rangeNote(range, props.market) }}
              <template v-if="hitRate">
                <template v-if="hitRate.conclusive">
                  <NuxtLink
                    to="/placar"
                    class="ic-link"
                  >{{ hitRate.text }}</NuxtLink>.
                </template>
                <template v-else>
                  {{ hitRate.text }}
                  <NuxtLink
                    to="/placar"
                    class="ic-link"
                  >Ver o placar</NuxtLink>
                </template>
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
          A faixa deste ativo ainda não foi calculada.
        </p>
      </template>
    </DataState>
  </section>
</template>
