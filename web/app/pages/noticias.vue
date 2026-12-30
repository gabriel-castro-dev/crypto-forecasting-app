<script setup lang="ts">
import { ECONOMY_TOPICS } from '~/composables/useMarketNews'
import { marketDayView } from '~/utils/market-day'
import { newsTabOf, newsTabs } from '~/utils/news-topics'

/** Notícias: como foi o dia, o que mexeu com o meu dinheiro e o que mais está acontecendo? */
useHead({ title: 'Notícias' })

const route = useRoute()
const tab = computed(() => newsTabOf(route.query.assunto))
const tabs = computed(() => newsTabs(tab.value))

const session = useMarketSession()
/** Sem o resumo do pregão, a tela começa nos assuntos. */
const day = computed(() => (session.data.value ? marketDayView(session.data.value) : null))
const dayHeadlines = computed(() => day.value?.headlines.slice(0, 3) ?? [])

const context = useNewsContext()
const portfolioNews = usePortfolioHeadlines()
const economy = useTopicNews(ECONOMY_TOPICS)
</script>

<template>
  <div>
    <ScreenHeader
      title="Notícias"
      :class="tab === 'tudo' ? 'mb-2.5!' : 'mb-2.5! md:mb-[1.5625rem]!'"
    />

    <template v-if="tab === 'tudo'">
      <NewsDaySkeleton v-if="session.phase.value === 'loading'" />
      <NewsDay
        v-else-if="day"
        :day="day"
        :headlines="dayHeadlines"
      />
    </template>

    <LinkTabs
      label="Assunto"
      class="mt-0! mb-[1.3125rem]!"
      :items="tabs"
    />

    <NewsOverview
      v-if="tab === 'tudo'"
      :portfolio="portfolioNews"
      :economy="economy"
      :day="day"
      :already-shown="dayHeadlines"
      :context="context"
    />
    <NewsTopicList
      v-else-if="tab === 'carteira'"
      title="Da sua carteira"
      by="paper"
      :news="portfolioNews"
      :context="context"
    >
      <template #missing>
        <EmptyState
          icon="i-ph-wallet-bold"
          title="Você ainda não tem carteira"
          description="Com ela, aparecem aqui as notícias e os documentos que citam os seus papéis."
          :actions="[{ label: 'Montar a carteira', to: '/carteira' }]"
        />
      </template>
    </NewsTopicList>
    <NewsPayoutsTab
      v-else-if="tab === 'dividendos'"
      :context="context"
    />
    <NewsTopicList
      v-else-if="tab === 'economia'"
      title="Economia e mundo"
      by="subject"
      :news="economy"
      :context="context"
    />
    <NewsAnalystsTab v-else-if="tab === 'analistas'" />
    <NewsRulesTab
      v-else
      :context="context"
    />
  </div>
</template>
