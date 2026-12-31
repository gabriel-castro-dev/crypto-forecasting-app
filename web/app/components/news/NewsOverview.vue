<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { NewsContext } from '~/composables/useMarketNews'
import type { PagedNews } from '~/composables/usePagedNews'
import type { NewsItem } from '~/types/news'
import type { MarketDayView } from '~/utils/market-day'
import { describeError, messageOf } from '~/utils/api-errors'
import { isRecent, variedHeadlines } from '~/utils/news-feed'
import { newsTopicRoute } from '~/utils/news-topics'

/**
 * "Tudo": um pouco de cada assunto. Cada seção carrega sozinha, e a mesma manchete aparece uma vez
 * só, na primeira em que couber. As falhas das notícias viram um aviso só, com um botão.
 */
const props = defineProps<{ portfolio: PagedNews, economy: PagedNews, context: NewsContext, day: MarketDayView | null, alreadyShown: readonly NewsItem[] }>()
const { portfolio, economy } = props
const { effects, loading: contextLoading } = props.context

/** Quantas manchetes por seção; no celular, menos. */
const MINE = { count: 4, mobile: 3 }
const ECONOMY = { count: 6, mobile: 3 }
const OPINIONS = { count: 3, mobile: 2 }
const RULES = 2

const analysts = useTopicNews(['analysts'])
// Sem duas mudanças aprovadas, as manchetes de imposto completam a seção.
const tax = ruleChanges.length < RULES ? useTopicNews(['tax']) : null

const hasPortfolio = computed(() => portfolio.first.phase.value !== 'missing')
const cited = computed(() => portfolio.items.value.filter(item => isRecent(item)).slice(0, MINE.count))
const pool = computed(() => (economy.first.data.value?.items ?? []).filter(item => isRecent(item) && !props.alreadyShown.some(shown => shown.id === item.id)))
/** Ninguém citou os papéis: o que costuma mexer com as classes que a pessoa tem. */
const related = computed(() => (!cited.value.length && hasPortfolio.value
  ? variedHeadlines(pool.value.filter(item => item.label && effects.value.has(item.label.id)), MINE.count)
  : []))
const world = computed(() => {
  const used = new Set([...cited.value, ...related.value].map(item => item.id))
  // Como foi o pregão já está no topo da tela.
  return variedHeadlines(pool.value.filter(item => !used.has(item.id) && item.topic !== 'market_close'), ECONOMY.count)
})
const opinions = computed(() => analysts.items.value.filter(item => isRecent(item)).slice(0, OPINIONS.count))
const taxNews = computed(() => (tax?.items.value ?? []).filter(item => isRecent(item)).slice(0, RULES - ruleChanges.length))

const waiting = (phase: string) => phase === 'loading'
const mineLoading = computed(() => waiting(portfolio.first.phase.value)
  || (!cited.value.length && hasPortfolio.value && (waiting(economy.first.phase.value) || contextLoading.value)))
const showsMine = computed(() => mineLoading.value || cited.value.length > 0 || related.value.length > 0)

const sources = [portfolio.first, economy.first, analysts.first]
const failed = computed(() => sources.filter(source => source.phase.value === 'error'))
const unavailable = computed(() => economy.first.phase.value === 'unavailable')
const updatedAt = computed(() => economy.first.data.value?.updated_at ?? portfolio.first.data.value?.updated_at)
const nothingNew = computed(() => !showsMine.value && !world.value.length && !opinions.value.length
  && economy.first.phase.value === 'ready' && analysts.first.phase.value === 'ready')

const retry = () => Promise.all(failed.value.map(source => source.refresh()))
</script>

<template>
  <div class="grid grid-cols-[minmax(0,1fr)] gap-8 md:gap-11">
    <NewsFeedNote
      v-if="updatedAt"
      class="empty:hidden"
      warning
      :updated-at="updatedAt"
    />
    <ErrorState
      v-if="failed.length === sources.length"
      title="Não conseguimos carregar as notícias"
      :description="messageOf(failed[0]!.error.value)"
      :detail="describeError(failed[0]!.error.value)"
      @retry="retry"
    />
    <AppNotice
      v-else-if="failed.length"
      kind="error"
      title="Parte das notícias não carregou"
      :description="messageOf(failed[0]!.error.value)"
    >
      <template #actions>
        <UButton
          color="neutral"
          variant="outline"
          icon="i-ph-arrows-clockwise-bold"
          label="Tentar de novo"
          @click="retry"
        />
      </template>
    </AppNotice>
    <EmptyState
      v-else-if="unavailable"
      icon="i-ph-newspaper-bold"
      title="Notícias ainda não estão disponíveis"
      description="Estamos preparando esta parte."
    />
    <p
      v-else-if="nothingNew"
      class="text-toned"
    >
      Nenhuma notícia nova nos últimos 7 dias.
    </p>

    <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-8 wide:grid-cols-[minmax(0,1fr)_21.25rem] wide:gap-9 desk:grid-cols-[minmax(0,1fr)_25rem] desk:gap-14">
      <section
        v-if="showsMine"
        aria-labelledby="da-carteira"
        :aria-busy="mineLoading"
      >
        <h2
          id="da-carteira"
          class="ic-h2"
        >
          {{ related.length ? 'O que pode mexer com o que você tem' : 'Da sua carteira' }}
        </h2>
        <div
          v-if="mineLoading"
          role="status"
        >
          <span class="sr-only">Carregando as notícias da sua carteira…</span>
          <NewsSkeleton aria-hidden="true" />
        </div>
        <template v-else>
          <p
            v-if="related.length"
            class="mt-1 max-w-[72ch] text-pretty text-toned"
          >
            Nenhuma notícia dos últimos 7 dias cita os seus papéis. Estas falam de assuntos que costumam mexer com eles.
          </p>
          <NewsHeadlines
            class="mt-1.5"
            :items="cited.length ? cited : related"
            :by="cited.length ? 'paper' : 'subject'"
            :context="props.context"
            :mobile-count="MINE.mobile"
          />
          <NuxtLink
            v-if="cited.length"
            :to="newsTopicRoute('carteira')"
            class="ic-link mt-0.5 inline-flex min-h-11 items-center"
          >Ver mais da sua carteira</NuxtLink>
        </template>
      </section>
      <NewsEconomy
        v-else
        :items="world"
        :loading="waiting(economy.first.phase.value)"
        :context="props.context"
        :mobile-count="ECONOMY.mobile"
      />
      <NewsPayouts />
    </div>

    <NewsEconomy
      v-if="showsMine"
      columns
      :items="world"
      :loading="waiting(economy.first.phase.value)"
      :context="props.context"
      :mobile-count="ECONOMY.mobile"
    />

    <div
      v-if="opinions.length || ruleChanges.length || taxNews.length"
      class="grid grid-cols-[minmax(0,1fr)] items-start gap-8 wide:gap-9 desk:gap-14"
      :class="opinions.length ? 'wide:grid-cols-[minmax(0,1fr)_21.25rem] desk:grid-cols-[minmax(0,1fr)_23.125rem]' : ''"
    >
      <NewsOpinionList
        v-if="opinions.length"
        :items="opinions"
        :mobile-count="OPINIONS.mobile"
      />
      <section
        v-if="ruleChanges.length || taxNews.length"
        :class="opinions.length ? 'wide:mt-[1.375rem]' : ''"
        aria-labelledby="regras"
      >
        <h2
          id="regras"
          class="ic-h2-2 max-md:text-[1.3125rem]"
        >
          Regras e impostos
        </h2>
        <NewsRules
          v-if="ruleChanges.length"
          class="mt-1.5"
          :context="props.context"
          :limit="RULES"
        />
        <NewsHeadlines
          v-if="taxNews.length"
          class="mt-1.5"
          :items="taxNews"
          by="subject"
          :context="props.context"
        />
        <NuxtLink
          :to="newsTopicRoute('regras')"
          class="ic-link mt-0.5 inline-flex min-h-11 items-center"
        >{{ ruleChanges.length ? 'Ver todas as mudanças' : 'Ver mais de regras e impostos' }}</NuxtLink>
      </section>
    </div>

    <NewsFeedNote
      v-if="updatedAt"
      class="md:-mt-7"
      :updated-at="updatedAt"
    >
      {{ props.day?.numbers?.dollar ? 'Dólar: cotação oficial do Banco Central, do começo da tarde.' : '' }}
    </NewsFeedNote>
  </div>
</template>
