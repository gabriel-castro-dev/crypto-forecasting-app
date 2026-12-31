<script setup lang="ts">
import type { MarketPayout } from '~/types/news'
import { byPayment } from '~/utils/market-payouts'
import { newsTopicRoute } from '~/utils/news-topics'

/** "Dividendos anunciados" em Tudo: até 3 da pessoa e 2 de outras empresas. */
const { source } = useMarketPayouts()
const OTHERS = 'Outras empresas'

const mine = computed(() => source.data.value?.mine ?? null)
const others = computed(() => source.data.value?.others)
const total = computed(() => (mine.value?.length ?? 0) + (others.value?.total ?? 0))
const groups = computed(() => {
  const paying = byPayment((mine.value ?? []).filter(payout => payout.you_receive != null)).slice(0, 3)
  const list: { title: string, items: MarketPayout[] }[] = [
    { title: 'Para você', items: paying },
    { title: OTHERS, items: (others.value?.items ?? []).slice(0, paying.length ? 2 : 4) },
  ]
  return list.filter(group => group.items.length)
})
const intro = computed(() => {
  if (!total.value) return 'Nenhuma empresa anunciou nos últimos 15 dias.'
  const nothingMine = mine.value && !mine.value.length ? 'Nenhum dos seus papéis anunciou nos últimos 15 dias. ' : ''
  return `${nothingMine}No quadradinho, o dia do pagamento.`
})
</script>

<template>
  <section aria-labelledby="dividendos">
    <h2
      id="dividendos"
      class="ic-h2-2 max-md:text-[1.3125rem]"
    >
      Dividendos anunciados
    </h2>
    <DataState
      class="mt-1"
      :source="source"
      loading-label="Carregando os dividendos…"
      error-title="Não conseguimos carregar os dividendos"
      unavailable-title="Dividendos ainda não estão disponíveis"
    >
      <template #skeleton>
        <div class="mt-3 grid gap-2.5">
          <USkeleton
            v-for="i in 5"
            :key="i"
            class="h-[3.125rem] rounded-control"
          />
        </div>
      </template>
      <template #unavailable>
        <p class="text-sm text-toned">
          Dividendos ainda não estão disponíveis.
        </p>
      </template>
      <p class="text-sm text-pretty text-toned">
        {{ intro }}
      </p>
      <template
        v-for="group in groups"
        :key="group.title"
      >
        <h3
          class="mt-3 text-sm font-semibold text-toned"
          :class="groups.length === 1 && group.title === OTHERS ? 'sr-only' : ''"
        >
          {{ group.title }}
        </h3>
        <ul class="mt-2 grid gap-2.5">
          <NewsPayoutLine
            v-for="payout in group.items"
            :key="`${payout.symbol}:${payout.kind}:${payout.record_date}:${payout.payment_date}`"
            :payout="payout"
          />
        </ul>
      </template>
      <NuxtLink
        v-if="total"
        :to="newsTopicRoute('dividendos')"
        class="ic-link mt-1 inline-flex min-h-11 items-center"
      >
        {{ total === 1 ? 'Ver o anúncio' : `Ver os ${total} anúncios` }}
      </NuxtLink>
    </DataState>
  </section>
</template>
