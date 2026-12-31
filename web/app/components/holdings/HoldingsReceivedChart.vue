<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { monthBars } from '~/utils/bars'
import { formatMoney } from '~/utils/br-format'
import { formatNumber } from '~/utils/format'
import { rem } from '~/utils/scale'

/** Proventos recebidos por mês. O valor de cada barra está escrito nela; o leitor de tela lê a lista. */
const props = defineProps<{ year: number, months: readonly number[] }>()

const HEIGHT = 188
const { hidden } = useHiddenValues()
const isMobile = useMediaQuery('(max-width: 767px)')
const now = new Date()
/** Neste ano, até o mês atual; o futuro não é zero. */
const last = computed(() => (props.year === now.getFullYear() ? now.getMonth() : 11))
const all = computed(() => props.months.map((amount, i) => ({ month: `${props.year}-${String(i + 1).padStart(2, '0')}`, value: i > last.value || !amount ? null : amount })))
const start = computed(() => (isMobile.value ? Math.max(0, last.value - 5) : 0))
const shown = computed(() => (isMobile.value ? all.value.slice(start.value, start.value + 6) : all.value))
const chart = computed(() => monthBars(shown.value, HEIGHT))
</script>

<template>
  <p
    v-if="hidden"
    class="ic-block grid min-h-[11.75rem] place-items-center p-6 text-center text-toned"
  >
    Valores ocultos. Mostre os valores para ver o gráfico.
  </p>
  <div v-else>
    <ul class="sr-only">
      <li
        v-for="(bar, i) in chart.bars"
        :key="shown[i]!.month"
      >
        {{ bar.label }}: {{ bar.value === null ? 'nada recebido' : formatMoney(bar.value, { decimals: 2 }) }}
      </li>
    </ul>
    <div
      class="grid"
      :style="{ gridTemplateColumns: `repeat(${shown.length}, minmax(0, 1fr))` }"
      aria-hidden="true"
    >
      <div
        v-for="(bar, i) in chart.bars"
        :key="shown[i]!.month"
        class="text-center"
      >
        <div
          class="flex flex-col justify-end border-b-2 border-(--ic-text)"
          :style="{ height: rem(HEIGHT) }"
        >
          <template v-if="bar.value !== null">
            <span class="text-sm leading-[1.4] font-semibold">{{ formatNumber(bar.value, 0) }}</span>
            <span
              class="mx-[3px] block rounded-t-[8px] bg-(--ic-line)"
              :style="{ height: rem(bar.height) }"
            />
          </template>
        </div>
        <span
          class="mx-[3px] mt-2.5 block rounded-control py-[3px] font-semibold"
          :class="i + start === last && props.year === now.getFullYear() ? 'bg-sun text-on-sun' : ''"
        >{{ bar.label }}</span>
      </div>
    </div>
  </div>
</template>
