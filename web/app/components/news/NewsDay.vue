<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import type { NewsItem } from '~/types/news'
import { formatNumber, formatPercent, toneOf } from '~/utils/format'
import { dayLineNote, portfolioEffect, type MarketDayView } from '~/utils/market-day'

/** O dia: como foi a bolsa, o efeito na carteira, Ibovespa, dólar e as maiores altas e baixas. */
const props = defineProps<{ day: MarketDayView, headlines: readonly NewsItem[] }>()

/** Abaixo disto as etiquetas da linha não cabem em uma fileira. */
const fitsLine = useMediaQuery('(min-width: 1200px)')
const effect = computed(() => (props.day.numbers ? portfolioEffect(props.day.numbers) : null))
const note = computed(() => (props.day.numbers ? dayLineNote(props.day.numbers) : ''))
const hasMovers = computed(() => !!(props.day.numbers?.gainers.length || props.day.numbers?.losers.length))
const dollarChange = computed(() => props.day.numbers?.dollar?.change_pct)
</script>

<template>
  <section
    class="mb-[1.625rem]"
    aria-labelledby="titulo-dia"
  >
    <div class="grid gap-x-10 gap-y-[1.125rem] md:grid-cols-[minmax(0,1fr)_auto] md:items-end">
      <div>
        <h2
          id="titulo-dia"
          class="mb-1.5 text-[min(2.75rem,11.3vw)] leading-[1.05] font-extrabold tracking-[-0.02em] md:text-[3.625rem] desk:text-[4.125rem]"
        >
          {{ props.day.title }}
        </h2>
        <p
          v-if="props.day.lead"
          class="ic-lead text-pretty"
        >
          {{ props.day.lead }}
        </p>
        <p
          v-else-if="effect"
          class="ic-lead text-pretty"
        >
          <NewsDayEffect :effect="effect" />
          <template v-if="effect.pulled">
            {{ ` ${effect.pulled}` }}<span
              v-if="effect.held"
              class="max-md:hidden"
            >; {{ effect.held }}</span>.
          </template>
        </p>
        <p class="ic-meta text-pretty">
          {{ props.day.date }}
          <NewsDayEffect
            v-if="props.day.isClosedDay && effect"
            :effect="effect"
          />
          <span
            v-if="props.day.more"
            :class="props.day.isClosedDay ? '' : 'max-md:hidden'"
          >{{ props.day.more }}</span>
        </p>
      </div>
      <dl
        v-if="props.day.numbers"
        class="grid grid-cols-2 gap-3 md:flex md:gap-9"
      >
        <div
          v-if="props.day.numbers.ibovespa"
          class="max-md:grid max-md:grid-cols-[auto_1fr] max-md:items-baseline max-md:gap-x-2"
        >
          <dt class="text-sm text-toned max-md:col-span-2">
            Ibovespa
          </dt>
          <dd class="num text-[1.4375rem] leading-[1.2] font-bold whitespace-nowrap">
            {{ formatNumber(props.day.numbers.ibovespa.points, 0) }}
          </dd>
          <dd class="text-sm text-toned">
            pontos
          </dd>
        </div>
        <div
          v-if="props.day.numbers.dollar"
          class="max-md:grid max-md:grid-cols-[auto_1fr] max-md:items-baseline max-md:gap-x-2"
        >
          <dt class="text-sm text-toned max-md:col-span-2">
            Dólar
          </dt>
          <dd class="text-[1.4375rem] leading-[1.2] font-bold whitespace-nowrap">
            <MoneyValue
              :value="props.day.numbers.dollar.rate"
              :decimals="2"
            />
          </dd>
          <!-- Subir ou cair não é ganho nem perda para todo mundo: tem sinal, mas não tem cor. -->
          <dd
            v-if="toneOf(dollarChange)"
            class="num text-sm text-toned"
          >
            {{ formatPercent(dollarChange) }}
          </dd>
        </div>
      </dl>
    </div>

    <template v-if="props.day.numbers && hasMovers">
      <template v-if="fitsLine">
        <NewsDayLine
          class="mt-[1.875rem]"
          :numbers="props.day.numbers"
        />
        <p class="ic-meta mt-3.5 text-pretty">
          {{ note }}
        </p>
      </template>
      <NewsMoverLists
        v-else
        class="mt-[1.125rem]"
        :numbers="props.day.numbers"
      />
    </template>

    <ul
      v-if="props.headlines.length"
      class="mt-3 max-w-[53.75rem]"
    >
      <NewsHeadline
        v-for="item in props.headlines"
        :key="item.id"
        :item="item"
        code="Bolsa"
      />
    </ul>
  </section>
</template>
