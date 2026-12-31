<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { withLivePrices } from '~/utils/home'
import { legacyTarget } from '~/utils/legacy-routes'
import { BIG_SCREEN } from '~/utils/scale'

/** Início: quanto tenho, por que mudou, o que preciso fazer e para onde vai? (Design.md, seção 6) */
const route = useRoute()
// Links muito antigos abriam o gráfico em `/?symbol=`.
if (route.query.symbol) await navigateTo(legacyTarget('/graficos', route.query), { replace: true })

useHead({ title: 'Início' })

const source = usePortfolioWealth()
const wealth = computed(() => source.data.value?.wealth ?? null)
/** Cópia de quando ainda não havia carteira: esperar a resposta em vez de mostrar o convite. */
const doubtful = computed(() => source.copy.value !== null && !wealth.value)
const invited = computed(() => source.phase.value === 'ready' && !wealth.value && !doubtful.value)

/** Só o topo usa o preço do momento, quando há; o resto da tela fala do último pregão fechado. */
const portfolio = usePortfolioSummary({ background: true })
const closing = computed(() => portfolio.data.value?.summary ?? null)
const live = useLivePortfolio(closing)
const now = computed(() => wealth.value && withLivePrices(wealth.value, closing.value, live.summary.value))

const seeNow = useSeeNow()
const isMobile = useMediaQuery('(max-width: 767px)')
const isWide = useMediaQuery('(min-width: 1100px)')
const isBig = useMediaQuery(BIG_SCREEN)
const seeNowItems = computed(() => seeNow.items.value.slice(0, isMobile.value ? 2 : 3))

const day = computed(() => now.value?.day ?? null)
const hasMovers = computed(() => (day.value?.items.length ?? 0) > 1)
const upcoming = computed(() => wealth.value?.upcoming ?? [])
/** No computador, "Vai cair na conta" sobe quando sobra lugar ao lado do valor. */
const upcomingOnTop = computed(() => isWide.value && upcoming.value.length > 0 && (!hasMovers.value || (seeNow.ready.value && !seeNowItems.value.length)))
const upcomingBelow = computed(() => upcoming.value.length > 0 && !upcomingOnTop.value)
const hasSide = computed(() => !seeNow.ready.value || seeNowItems.value.length > 0 || upcomingOnTop.value)
</script>

<template>
  <div>
    <ScreenHeader
      title="Início"
      portfolio
      profile
      :bell="!invited && source.phase.value !== 'error'"
      class="mb-2! md:mb-0!"
    />

    <DataState
      :source="source"
      loading-label="Carregando sua carteira…"
      error-title="Não conseguimos carregar sua carteira"
      unavailable-title="Sua carteira ainda não está disponível"
      page
    >
      <template #skeleton>
        <HomeSkeleton />
      </template>
      <template #unavailable>
        <PortfolioUnavailable class="mt-6" />
      </template>
      <template #default>
        <HomeSkeleton v-if="doubtful" />
        <div
          v-else-if="!wealth || !now"
          class="mt-[1.375rem] grid gap-8"
        >
          <!-- Só com código não reconhecido a carteira ainda não vale nada, e a pergunta é o caminho. -->
          <HomeSeeNow
            v-if="seeNowItems.length"
            :items="seeNowItems"
          />
          <PortfolioInvite heading-level="h2" />
        </div>
        <div
          v-else
          class="grid grid-cols-[minmax(0,1fr)] gap-8 md:gap-11"
        >
          <div
            class="grid grid-cols-[minmax(0,1fr)] gap-x-[3.25rem] wide:grid-rows-[auto_1fr]"
            :class="hasSide ? 'wide:grid-cols-[minmax(0,1.75fr)_minmax(18.75rem,1fr)] desk:grid-cols-[minmax(0,776fr)_minmax(0,428fr)]' : ''"
          >
            <HomeTop
              :wealth="wealth"
              :now="now"
              :live-note="live.note.value"
              :source="source"
              :is-mobile="isMobile"
            />
            <div
              v-if="hasSide"
              class="mt-8 grid content-start gap-8 wide:row-span-2 wide:mt-0 wide:gap-[1.875rem] wide:pt-3.5"
            >
              <HomeSeeNowSkeleton v-if="!seeNow.ready.value" />
              <HomeSeeNow
                v-else-if="seeNowItems.length"
                :items="seeNowItems"
              />
              <HomeUpcoming
                v-if="upcomingOnTop"
                :items="upcoming"
                :roomy="isBig && !seeNowItems.length"
              />
            </div>
            <HomeMonths
              class="mt-8 md:mt-[2.125rem]"
              :wealth="wealth"
              :is-mobile="isMobile"
              :tall="upcomingOnTop && seeNowItems.length > 0"
            />
          </div>

          <HomeYear
            v-if="wealth.year"
            :year="wealth.year"
            :wealth="wealth"
          />

          <div
            class="grid grid-cols-[minmax(0,1fr)] gap-8 md:gap-11 wide:gap-14"
            :class="upcomingBelow || hasMovers ? 'wide:grid-cols-[minmax(0,1fr)_minmax(18.75rem,23.125rem)] big:grid-cols-[minmax(0,776fr)_minmax(0,428fr)] big:gap-x-[3.25rem]' : ''"
          >
            <HomeProjection
              :wealth="wealth"
              :is-mobile="isMobile"
            />
            <div
              v-if="upcomingBelow || hasMovers"
              class="grid content-start gap-8 wide:gap-[1.875rem]"
            >
              <HomeUpcoming
                v-if="upcomingBelow"
                :items="upcoming"
              />
              <HomeMovers
                v-if="day && hasMovers"
                :day="day"
                :classes="wealth.classes"
                :is-mobile="isMobile"
              />
            </div>
          </div>
        </div>
      </template>
    </DataState>
  </div>
</template>
