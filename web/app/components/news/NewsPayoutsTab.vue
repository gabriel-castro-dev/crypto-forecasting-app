<script setup lang="ts">
import type { NewsContext } from '~/composables/useMarketNews'
import type { MarketPayout } from '~/types/news'
import { assetName } from '~/utils/asset-name'
import { assetPath } from '~/utils/assets'
import { formatNearDay } from '~/utils/br-format'
import { byPayment, payoutsHeadline, perUnit } from '~/utils/market-payouts'
import { PAYOUT_KIND, RECORD_DATE_HELP, unitMoney } from '~/utils/payouts'

/** Assunto Dividendos: a tabela do que foi anunciado e, embaixo, as manchetes. */
const props = defineProps<{ context: NewsContext }>()

const { source, hasMore, showMore } = useMarketPayouts()
/** O valor de empresa pode demorar dias para sair nas fontes oficiais; a manchete sai no mesmo dia. */
const news = useTopicNews(['payouts'])
const newsList = useTemplateRef<{ $el: HTMLElement }>('newsList')

const OPTIONS = [{ value: 'all', label: 'Todas' }, { value: 'mine', label: 'Só o que tenho' }] as const
const shown = ref<'all' | 'mine'>('all')

const mine = computed(() => source.data.value?.mine ?? null)
const headline = computed(() => payoutsHeadline(mine.value))
const groups = computed(() => {
  const others = source.data.value?.others.items ?? []
  const list: { title: string, items: readonly MarketPayout[] }[] = [
    { title: 'Da sua carteira', items: byPayment(mine.value ?? []) },
    { title: mine.value ? 'Outras empresas' : 'Anunciados', items: shown.value === 'mine' ? [] : others },
  ]
  return list.filter(group => group.items.length)
})
const keyOf = (payout: MarketPayout) => `${payout.symbol}:${payout.kind}:${payout.record_date}:${payout.payment_date}:${payout.gross_per_unit}`
const columns = 'grid-cols-[3.875rem_1.5fr_repeat(5,minmax(0,1fr))]'
</script>

<template>
  <div class="grid grid-cols-[minmax(0,1fr)] gap-8 md:gap-11">
    <DataState
      :source="source"
      loading-label="Carregando os dividendos…"
      error-title="Não conseguimos carregar os dividendos"
      unavailable-title="Dividendos ainda não estão disponíveis"
    >
      <template #skeleton>
        <USkeleton class="h-9 w-3/5" />
        <NewsSkeleton
          class="mt-6"
          :rows="6"
        />
      </template>
      <div class="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <div>
          <h2 class="mb-1 text-[1.625rem] leading-[1.1] font-extrabold tracking-[-0.01em] text-balance md:text-[2.125rem]">
            {{ headline.title }}
          </h2>
          <p class="ic-lead">
            <PersonalText
              :parts="headline.lead"
              class="[&_.num]:font-bold"
            />
          </p>
        </div>
        <SegmentedControl
          v-if="mine"
          v-model="shown"
          :options="OPTIONS"
          label="Mostrar"
        />
      </div>

      <p
        v-if="!groups.length"
        class="mt-5 text-toned"
      >
        {{ shown === 'mine' ? 'Nenhum dos seus papéis anunciou nos últimos 15 dias.' : 'Nenhuma empresa anunciou nos últimos 15 dias.' }}
      </p>

      <!-- Computador: tabela com a linha inteira clicável. -->
      <div
        v-if="groups.length"
        role="table"
        aria-label="Dividendos anunciados"
        class="mt-4 hidden wide:block"
      >
        <div role="rowgroup">
          <div
            role="row"
            class="grid items-center gap-3.5 px-3.5 py-0.5 text-sm text-toned"
            :class="columns"
          >
            <span
              role="columnheader"
              class="col-start-2"
            >Papel</span>
            <span role="columnheader">Tipo</span>
            <span
              role="columnheader"
              class="text-right"
            >Valor</span>
            <span
              role="columnheader"
              class="text-right"
            >Ter até <HelpTip
              class="-mr-1.5 -ml-1.5"
              term="Ter até"
              :text="RECORD_DATE_HELP"
            /></span>
            <span
              role="columnheader"
              class="text-right"
            >Pagamento</span>
            <span
              role="columnheader"
              class="text-right"
            >{{ mine ? 'Você recebe' : '' }}</span>
          </div>
        </div>
        <div
          v-for="group in groups"
          :key="group.title"
          role="rowgroup"
          :aria-label="group.title"
        >
          <h3
            class="ic-h2-2 mt-[1.125rem] mb-1 ml-3.5"
            role="presentation"
          >
            {{ group.title }}
          </h3>
          <div
            v-for="payout in group.items"
            :key="keyOf(payout)"
            role="row"
            class="relative grid min-h-[4.625rem] items-center gap-3.5 rounded-control px-3.5 transition-colors duration-160 hover:bg-surface-2"
            :class="columns"
          >
            <ClassTile
              aria-hidden="true"
              :asset-class="payout.asset_class"
              :date="payout.payment_date"
              code="Sem data"
            />
            <span
              role="rowheader"
              class="min-w-0"
            >
              <NuxtLink
                :to="assetPath('b3', payout.symbol)"
                class="font-bold after:absolute after:inset-0 after:rounded-control focus-visible:outline-none focus-visible:after:outline-3 focus-visible:after:outline-(--ic-focus)"
                translate="no"
              >{{ payout.symbol }}</NuxtLink>
              <span class="block truncate text-sm text-toned">{{ assetName(payout.symbol, payout.name) }}</span>
            </span>
            <span role="cell">{{ PAYOUT_KIND[payout.kind] }}</span>
            <span
              role="cell"
              class="num text-right"
            >{{ unitMoney(payout.gross_per_unit) }}<span class="block text-sm leading-[1.25] text-toned">{{ perUnit(payout) }}</span></span>
            <span
              role="cell"
              class="num text-right"
            >{{ formatNearDay(payout.record_date) }}</span>
            <span
              role="cell"
              class="num text-right"
            >{{ payout.payment_date ? formatNearDay(payout.payment_date) : 'Sem data' }}</span>
            <span
              role="cell"
              class="text-right"
            >
              <MoneyValue
                v-if="payout.you_receive != null"
                class="font-bold"
                :value="payout.you_receive"
                personal
                :decimals="2"
              />
              <span
                v-else-if="payout.is_held"
                class="text-sm text-toned"
              >Comprou depois</span>
            </span>
          </div>
        </div>
      </div>

      <div
        v-if="groups.length"
        class="mt-5 grid gap-6 wide:hidden"
      >
        <section
          v-for="group in groups"
          :key="group.title"
        >
          <h3 class="ic-h2-2 mb-2.5">
            {{ group.title }}
          </h3>
          <ul class="grid gap-3">
            <NewsPayoutLine
              v-for="payout in group.items"
              :key="keyOf(payout)"
              :payout="payout"
            />
          </ul>
        </section>
      </div>

      <UButton
        v-if="hasMore && shown === 'all'"
        class="mt-3"
        color="neutral"
        variant="outline"
        label="Mostrar mais"
        aria-label="Mostrar mais dividendos"
        :loading="source.updating.value"
        @click="showMore"
      />
      <p class="ic-meta mt-3.5 text-pretty">
        Valor por ação ou cota, antes do imposto. Ter até: quem tem o papel no fim desse dia recebe. No dia seguinte, o preço costuma cair perto do valor pago. Anúncios dos últimos 15 dias.
      </p>
    </DataState>

    <!-- Apoio: sem manchete, ou com falha, a tabela basta. -->
    <section
      v-if="news.items.value.length"
      class="max-w-[53.75rem] big:max-w-none"
      aria-labelledby="dividendos-jornais"
    >
      <h2
        id="dividendos-jornais"
        class="ic-h2"
      >
        Nos jornais
      </h2>
      <p class="mt-1 text-pretty text-toned">
        A manchete costuma sair antes do valor oficial, que pode levar alguns dias.
      </p>
      <NewsHeadlines
        ref="newsList"
        class="mt-1.5"
        big-columns
        by="paper"
        :items="news.items.value"
        :context="props.context"
      />
      <NewsMore
        :news="news"
        :list="newsList?.$el ?? null"
      />
      <NewsFeedNote
        class="mt-6"
        :updated-at="news.first.data.value?.updated_at"
      />
    </section>
  </div>
</template>
