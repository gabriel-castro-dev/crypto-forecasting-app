<script setup lang="ts">
import type { ApiData } from '~/composables/useApiData'
import type { Wealth } from '~/types/portfolio'
import { dayReason, exchangeDate, mayBeLate, noPriceNotice, onlyExchange, unavailableNotice, valueDates, withoutCloseText } from '~/utils/home'
import { formatPercent, toneOf } from '~/utils/format'
import { sessionPhrase } from '~/utils/portfolio'

/** Quanto tenho, o que mudou no último pregão, por quê e de quando são os valores. */
const props = defineProps<{
  wealth: Wealth
  /** Total e variação: do fechamento ou, com pregão aberto, do momento. */
  now: Pick<Wealth, 'total' | 'day'>
  /** De quando é o preço do momento. */
  liveNote: string | null
  source: Pick<ApiData<unknown>, 'copy' | 'updateFailed' | 'refresh'>
  isMobile: boolean
}>()

const day = computed(() => props.now.day ?? null)
const late = computed(() => props.source.copy.value !== null || mayBeLate(day.value?.session_date))
const phrase = computed(() => (day.value ? sessionPhrase(day.value.session_date, late.value) : ''))
const tone = computed(() => ({ up: 'text-rise', down: 'text-fall', flat: '' })[toneOf(day.value?.change) ?? 'flat'])
const percent = computed(() => (day.value?.change_pct == null ? '.' : ` (${formatPercent(day.value.change_pct)}).`))
const reason = computed(() => (day.value ? dayReason(day.value) : ''))
const missing = computed(() => (day.value ? withoutCloseText(day.value.without_close) : ''))
const dates = computed(() => valueDates(props.wealth, { short: props.isMobile, exchange: props.liveNote }))
const noPrice = computed(() => noPriceNotice(props.wealth.incomplete))
/** Nada do que a pessoa tem tem preço: R$ 0,00 seria mentira. */
const waitingPrices = computed(() => noPrice.value !== null && !props.wealth.classes.length)
const unavailable = computed(() => unavailableNotice(props.wealth.unavailable_classes))
</script>

<template>
  <section aria-label="Sua carteira">
    <div class="flex items-center gap-1 md:mt-2 md:gap-3.5">
      <p class="ic-value min-w-0">
        <template v-if="waitingPrices">
          Sem preço ainda
        </template>
        <PriceFlash
          v-else
          :value="props.now.total"
        >
          <MoneyValue
            class="[font-variant-numeric:normal]!"
            :value="props.now.total"
            personal
            :decimals="2"
          />
        </PriceFlash>
      </p>
      <HideValuesButton class="text-default" />
    </div>
    <p
      v-if="day"
      class="ic-lead text-pretty"
    >
      <b
        class="font-bold"
        :class="tone"
      >
        <MoneyValue
          :value="day.change"
          personal
          sign
          :decimals="2"
        /> {{ phrase }}
      </b>{{ percent }}
      <!-- No celular a lista "O que mexeu" conta o porquê; a frase fica para o leitor de tela. -->
      <span
        v-if="reason"
        class="max-md:sr-only"
      >{{ reason }}</span>
    </p>
    <DataDate
      :text="dates"
      :source="props.source"
    />
    <PortfolioOnlyExchange v-if="onlyExchange(props.wealth)" />
    <HomeMarketLine :session-date="day?.session_date ?? exchangeDate(props.wealth.classes)" />
    <p
      v-if="missing"
      class="ic-meta"
    >
      {{ missing }}
    </p>
    <HomeStalePrices
      v-if="!props.source.copy.value && !props.liveNote && mayBeLate(day?.session_date)"
      :session-date="day!.session_date"
    />
    <div
      v-if="noPrice || unavailable"
      class="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-2.5 rounded-control bg-unread px-4 py-3"
      role="note"
    >
      <UIcon
        name="i-ph-warning-circle-bold"
        class="mt-0.5 size-5"
        aria-hidden="true"
      />
      <div class="grid gap-1">
        <PersonalText
          v-if="noPrice"
          :parts="noPrice"
        />
        <p v-if="unavailable">
          {{ unavailable }}
        </p>
      </div>
    </div>
  </section>
</template>
