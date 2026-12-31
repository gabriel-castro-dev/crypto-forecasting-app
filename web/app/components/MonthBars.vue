<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { monthBars, type MonthBar } from '~/utils/bars'
import { formatMoney } from '~/utils/br-format'
import { formatNumber } from '~/utils/format'
import { roundPercent } from '~/utils/home'
import { rem } from '~/utils/scale'

/**
 * Quanto rendeu em cada mês: barras para cima e para baixo do zero, com o valor da carteira embaixo.
 * O último mês é o atual. No celular ficam só os últimos `mobileCount`. Com os valores ocultos, as
 * barras passam a porcentagem, se os meses trouxerem `pct`.
 */
const props = withDefaults(defineProps<{
  months: readonly MonthBar[]
  height?: number
  /** Dita no lugar dos meses antes de a carteira existir: "Sua carteira começou em março." */
  startNote?: string
  mobileCount?: number
}>(), { height: 196, startNote: '', mobileCount: 6 })

const { hidden } = useHiddenValues()
const isMobile = useMediaQuery('(max-width: 767px)')
const shown = computed(() => (isMobile.value ? props.months.slice(-props.mobileCount) : props.months))
/** Porcentagem no lugar dos valores da pessoa. */
const inPercent = computed(() => hidden.value && props.months.some(month => month.pct != null))
const chart = computed(() => monthBars(inPercent.value ? shown.value.map(month => ({ ...month, value: month.pct ?? null })) : shown.value, props.height))
const slot = computed(() => 100 / Math.max(shown.value.length, 1))
const empty = computed(() => {
  const first = shown.value.findIndex(month => month.value !== null)
  return first < 0 ? shown.value.length : first
})
const last = computed(() => shown.value.length - 1)

/** `+1.146`, sem sinal quando arredonda para zero. */
const barText = (value: number) => (inPercent.value ? roundPercent(value) : formatNumber(Math.round(value) || 0, 0, { sign: true }))
const thousands = (value: number | null | undefined) => (value == null ? '' : formatNumber(value / 1000, 1))
</script>

<template>
  <p
    v-if="hidden && !inPercent"
    class="ic-block grid place-items-center p-6 text-center text-toned"
    :style="{ minHeight: rem(props.height) }"
  >
    Valores ocultos. Mostre os valores para ver o gráfico.
  </p>
  <div v-else>
    <ul class="sr-only">
      <template
        v-for="(month, i) in shown"
        :key="month.month"
      >
        <li v-if="inPercent && month.pct != null">
          {{ chart.bars[i]?.label }} de {{ month.month.slice(0, 4) }}: rendeu {{ roundPercent(month.pct) }}
        </li>
        <li v-else-if="!inPercent && month.value !== null">
          {{ chart.bars[i]?.label }} de {{ month.month.slice(0, 4) }}: rendeu {{ formatMoney(month.value, { sign: true, decimals: 2 }) }}<template v-if="month.total != null">
            , carteira em {{ formatMoney(month.total, { decimals: 2 }) }}
          </template>
        </li>
      </template>
    </ul>

    <div aria-hidden="true">
      <div
        class="relative"
        :style="{ height: rem(props.height) }"
      >
        <span
          class="absolute inset-x-0 h-0.5 bg-(--ic-text)"
          :style="{ top: rem(chart.zero) }"
        />
        <span
          v-if="empty && props.startNote"
          class="absolute left-1 text-sm leading-[1.3] text-toned"
          :style="{ width: `${Math.max(empty * slot, 17)}%`, bottom: rem(props.height - chart.zero + 10) }"
        >{{ props.startNote }}</span>
        <template
          v-for="(bar, i) in chart.bars"
          :key="shown[i]!.month"
        >
          <template v-if="bar.value !== null">
            <span
              class="absolute"
              :class="bar.falls ? 'rounded-b-[8px] bg-fall-bar' : 'rounded-t-[8px] bg-rise-bar'"
              :style="{ left: `calc(${i * slot}% + 3px)`, width: `calc(${slot}% - 6px)`, height: rem(bar.height), top: rem(bar.top) }"
            />
            <span
              class="absolute text-center text-sm leading-[1.4] font-semibold"
              :style="{ left: `${i * slot}%`, width: `${slot}%`, top: rem(bar.labelTop) }"
            >{{ barText(bar.value) }}</span>
          </template>
        </template>
      </div>
      <div
        class="mt-2.5 grid text-center"
        :style="{ gridTemplateColumns: `repeat(${shown.length}, minmax(0, 1fr))` }"
      >
        <span
          v-for="(bar, i) in chart.bars"
          :key="shown[i]!.month"
          class="mx-[3px] rounded-control py-[3px] text-sm leading-[1.4]"
          :class="i === last ? 'bg-sun text-on-sun' : 'text-toned'"
        >
          <span
            class="block text-base leading-[1.4]"
            :class="[bar.value === null ? '' : 'font-semibold', i === last || bar.value === null ? '' : 'text-default']"
          >{{ bar.label }}</span>
          <span
            v-if="!inPercent"
            class="block"
          >{{ thousands(shown[i]!.total) || '\u00a0' }}</span>
        </span>
      </div>
    </div>
  </div>
</template>
