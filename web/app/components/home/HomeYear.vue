<script setup lang="ts">
import type { Wealth, WealthYear } from '~/types/portfolio'
import { cdiSentence, soldSentence, yearDecimals, yearTerms } from '~/utils/home'

/** O ano em uma conta: o que tinha, o que colocou, o que rendeu e o que foi para a conta. */
const props = defineProps<{ year: WealthYear, wealth: Wealth }>()

const { hidden } = useHiddenValues()
const terms = computed(() => yearTerms(props.year))
const decimals = computed(() => yearDecimals(props.year))
const comparison = computed(() => (hidden.value ? 'Os valores estão ocultos. Toque no olho, ao lado do total, para mostrar.' : [soldSentence(props.wealth), cdiSentence(props.year)].filter(Boolean).join(' ')))
const SPOKEN = { '+': 'mais', '−': 'menos' } as const
</script>

<template>
  <section
    class="ic-block grid items-center gap-x-9 gap-y-3 p-5 max-md:-mx-1 md:px-6 md:py-[1.375rem] desk:grid-cols-[auto_minmax(0,1fr)]"
    aria-labelledby="ano-em-uma-conta"
  >
    <h2
      id="ano-em-uma-conta"
      class="ic-h2 desk:col-span-2"
    >
      {{ props.year.year }} em uma conta
    </h2>
    <ul class="grid md:flex md:flex-wrap md:items-center md:gap-x-[0.8125rem] md:gap-y-3">
      <li
        v-for="(term, i) in terms"
        :key="term.key"
        class="grid grid-cols-[0.875rem_minmax(0,1fr)_auto] items-center gap-x-3 py-2 md:flex md:gap-[0.8125rem] md:py-0"
      >
        <span
          class="text-[1.3125rem] leading-none font-semibold text-toned md:text-[1.5625rem]"
          :class="i || term.operator === '−' ? '' : 'md:hidden'"
        >
          <template v-if="i || term.operator === '−'">
            <span aria-hidden="true">{{ term.operator }}</span><span class="sr-only">{{ SPOKEN[term.operator] }} </span>
          </template>
        </span>
        <span class="contents md:flex md:flex-col-reverse">
          <span class="leading-[1.2] text-toned md:text-sm md:leading-[1.2]">{{ term.label }}</span>
          <MoneyValue
            class="text-xl leading-[1.1] font-bold md:text-[1.75rem] md:tracking-[-0.01em]"
            :class="term.key === 'earned' ? (term.operator === '−' ? 'text-fall' : 'text-rise') : ''"
            :value="term.value"
            personal
            :decimals="decimals"
          />
        </span>
      </li>
      <li class="max-md:mt-1 max-md:-mr-3 md:flex md:items-center md:gap-[0.8125rem]">
        <span
          class="hidden text-[1.5625rem] leading-none font-semibold text-toned md:block"
          aria-hidden="true"
        >=</span>
        <span class="sr-only">igual a </span>
        <span class="grid grid-cols-[0.875rem_minmax(0,1fr)_auto] items-center gap-x-3 rounded-control bg-sun py-3 pr-3 text-on-sun max-md:-ml-2 max-md:pl-2 md:flex md:flex-col-reverse md:items-start md:px-4 md:py-2.5">
          <span
            class="text-[1.3125rem] leading-none font-semibold md:hidden"
            aria-hidden="true"
          >=</span>
          <span class="leading-[1.2] md:text-sm md:leading-[1.2]">na carteira hoje</span>
          <MoneyValue
            class="text-xl leading-[1.1] font-bold md:text-[1.75rem] md:tracking-[-0.01em]"
            :value="props.year.value"
            personal
            :decimals="decimals"
          />
        </span>
      </li>
    </ul>
    <p
      v-if="comparison"
      class="ic-meta max-w-[75ch] text-pretty"
    >
      {{ comparison }}
    </p>
  </section>
</template>
