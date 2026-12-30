<script setup lang="ts">
import type { ApiData } from '~/composables/useApiData'
import type { Summary } from '~/types/portfolio'
import { sessionPhrase } from '~/utils/portfolio'

/** Valor da carteira, variação do dia e de quando são os preços. */
const props = defineProps<{
  label: string
  summary: Summary
  source: Pick<ApiData<unknown>, 'copy' | 'updateFailed' | 'refresh'>
  /** De quando são os preços, quando são os do momento e não os do fechamento. */
  liveNote?: string | null
}>()

const behind = useMarketDelay()
const unpriced = computed(() => props.summary.unpriced_count)
/** Nenhum ativo tem preço: R$ 0,00 seria mentira. */
const waitingPrices = computed(() => unpriced.value > 0 && unpriced.value === props.summary.positions.length)
const late = computed(() => behind.value > 0 || props.source.copy.value !== null)
</script>

<template>
  <section :aria-label="props.label">
    <p class="text-toned">
      {{ props.label }}
    </p>
    <div class="flex items-center gap-2">
      <p class="ic-value">
        <template v-if="waitingPrices">
          Sem preço ainda
        </template>
        <PriceFlash
          v-else
          :value="props.summary.total"
        >
          <MoneyValue
            :value="props.summary.total"
            personal
            :decimals="2"
          />
        </PriceFlash>
      </p>
      <HideValuesButton />
    </div>
    <p
      v-if="props.summary.day_change_pct != null && props.summary.session_date"
      class="mt-1.5 flex flex-wrap items-baseline gap-x-2 text-[1.0625rem]"
    >
      <ChangeValue :value="props.summary.day_change_pct" />
      <MoneyValue
        class="text-toned"
        :value="props.summary.day_change"
        personal
        sign
        :decimals="2"
      />
      <span class="text-toned">{{ sessionPhrase(props.summary.session_date, late) }}</span>
    </p>
    <DataDate
      class="mt-2"
      :trade-date="props.summary.session_date"
      :stale="behind > 0"
      :sessions-behind="behind"
      :source="props.source"
      :live-note="props.liveNote"
    />
    <p
      v-if="unpriced"
      class="ic-meta mt-1 max-w-[60ch]"
    >
      {{ waitingPrices
        ? 'O valor aparece quando os preços chegarem, na manhã depois do próximo pregão.'
        : `${countOf(unpriced, 'ativo ainda está', 'ativos ainda estão')} sem preço e fora deste total. O preço chega na manhã depois do próximo pregão.` }}
    </p>
  </section>
</template>
