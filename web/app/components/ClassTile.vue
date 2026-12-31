<script setup lang="ts">
import { classFill, type WealthClass } from '~/utils/asset-class'
import { tileDate } from '~/utils/notifications'

/**
 * Quadradinho na cor da classe. Sempre diz algo: a data, se há data; senão, o código do papel ou uma
 * palavra curta ("Taxa"). Nunca um ícone. Sem classe conhecida, fica neutro.
 */
const props = withDefaults(defineProps<{
  assetClass?: WealthClass | null
  /** `2027-01-22`. Vence `code`. */
  date?: string | null
  code?: string
  /** md 62×56 · sm 52×50 (listas) · bell 62×52 e bell-short 62×42 (painel do sino) */
  size?: 'md' | 'sm' | 'bell' | 'bell-short'
}>(), { assetClass: null, date: null, code: '', size: 'md' })

const SIZE = {
  'md': { box: 'h-14 w-[3.875rem]', day: 'text-2xl leading-none' },
  'sm': { box: 'h-[3.125rem] w-[3.25rem]', day: 'text-[1.3125rem] leading-none' },
  'bell': { box: 'h-[3.25rem] w-[3.875rem]', day: 'text-2xl leading-none' },
  'bell-short': { box: 'h-[2.625rem] w-[3.875rem]', day: 'text-[1.1875rem] leading-none' },
} as const
const day = computed(() => (props.date ? tileDate(props.date) : null))
</script>

<template>
  <span
    class="flex shrink-0 flex-col items-center justify-center overflow-hidden rounded-control text-[0.90625rem] leading-[1.1] font-semibold"
    :class="[SIZE[props.size].box, classFill(props.assetClass)]"
    :translate="day ? undefined : 'no'"
  >
    <template v-if="day"><b
      class="font-bold"
      :class="SIZE[props.size].day"
    >{{ day.day }}</b> {{ day.month }}</template>
    <span
      v-else
      class="text-center"
      :class="props.code.length > 6 ? 'px-0.5 tracking-[-0.03em]' : 'px-1'"
    >{{ props.code }}</span>
  </span>
</template>
