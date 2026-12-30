<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { monthBars, type MonthBar } from '~/utils/bars'
import { formatMoney } from '~/utils/br-format'
import { formatNumber } from '~/utils/format'

/**
 * Quanto rendeu em cada mês: barras para cima e para baixo do zero, com o valor da carteira embaixo.
 * O último mês é o atual. No celular ficam só os últimos `mobileCount`.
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
const chart = computed(() => monthBars(shown.value, props.height))
const slot = computed(() => 100 / Math.max(shown.value.length, 1))
const empty = computed(() => {
  const first = shown.value.findIndex(month => month.value !== null)
  return first < 0 ? shown.value.length : first
})
const last = computed(() => shown.value.length - 1)

/** `+1.146`, sem sinal quando arredonda para zero. */
const whole = (value: number) => formatNumber(Math.round(value) || 0, 0, { sign: true })
const thousands = (value: number | null | undefined) => (value == null ? '' : formatNumber(value / 1000, 1))
</script>

<template>
  <p
    v-if="hidden"
    class="ic-block grid place-items-center p-6 text-center text-toned"
    :style="{ minHeight: `${props.height}px` }"
  >
    Valores ocultos. Mostre os valores para ver o gráfico.
  </p>
  <div v-else>
    <ul class="sr-only">
      <template
        v-for="(month, i) in shown"
        :key="month.month"
      >
        <li v-if="month.value !== null">
          {{ chart.bars[i]?.label }} de {{ month.month.slice(0, 4) }}: rendeu {{ formatMoney(month.value, { sign: true, decimals: 2 }) }}<template v-if="month.total != null">
            , carteira em {{ formatMoney(month.total, { decimals: 2 }) }}
          </template>
        </li>
      </template>
    </ul>

    <div aria-hidden="true">
      <div
        class="relative"
        :style="{ height: `${props.height}px` }"
      >
        <span
          class="absolute inset-x-0 h-0.5 bg-(--ic-text)"
          :style="{ top: `${chart.zero}px` }"
        />
        <span
          v-if="empty && props.startNote"
          class="absolute left-1 text-sm leading-[1.3] text-toned"
          :style="{ width: `${Math.max(empty * slot, 17)}%`, bottom: `${props.height - chart.zero + 10}px` }"
        >{{ props.startNote }}</span>
        <template
          v-for="(bar, i) in chart.bars"
          :key="shown[i]!.month"
        >
          <template v-if="bar.value !== null">
            <span
              class="absolute"
              :class="bar.falls ? 'rounded-b-[8px] bg-fall-bar' : 'rounded-t-[8px] bg-rise-bar'"
              :style="{ left: `calc(${i * slot}% + 3px)`, width: `calc(${slot}% - 6px)`, height: `${bar.height}px`, top: `${bar.top}px` }"
            />
            <span
              class="absolute text-center text-sm leading-[1.4] font-semibold"
              :style="{ left: `${i * slot}%`, width: `${slot}%`, top: `${bar.labelTop}px` }"
            >{{ whole(bar.value) }}</span>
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
          {{ thousands(shown[i]!.total) }}&nbsp;
        </span>
      </div>
    </div>
  </div>
</template>
