<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import type { HoldingsView } from '~/composables/useHoldings'
import type { WealthClass } from '~/utils/asset-class'
import { formatShare } from '~/utils/br-format'
import { formatPercent, toneOf } from '~/utils/format'
import type { GroupedColumn } from '~/utils/grouped-table'
import type { Holding } from '~/utils/holdings'

/** "O que tenho": blocos de classe e papéis, com a ficha ao lado. */
const props = defineProps<{ holdings: HoldingsView }>()
/** Chave do papel com a ficha aberta. */
const opened = defineModel<string | null>('opened', { default: null })

const { rows, groups, totals, dayPct, problems, summary, liveNote } = props.holdings
const filter = ref<WealthClass | null>(null)
// A classe some quando o último papel dela é apagado: a lista não pode ficar vazia por isso.
watch(groups, (now) => {
  if (filter.value && !now.some(group => group.assetClass === filter.value)) filter.value = null
})

const isDesk = useMediaQuery('(min-width: 1361px)')
/** Continua com o papel enquanto a folha se fecha. */
const shown = shallowRef<Holding | null>(null)
watch([opened, rows], () => {
  const row = rows.value.find(item => item.key === opened.value)
  if (row) shown.value = row
  else if (opened.value && !props.holdings.source.updating.value) opened.value = null
}, { immediate: true })
const open = computed({
  get: () => opened.value !== null && shown.value !== null,
  set: (value) => {
    if (!value) opened.value = null
  },
})
const beside = computed(() => open.value && isDesk.value)

const dayLabel = computed(() => {
  const session = summary.value?.session_date
  if (liveNote.value) return 'Hoje'
  return session ? `${session.slice(8, 10)}/${session.slice(5, 7)}` : 'No dia'
})
const COLUMNS = computed<GroupedColumn<Holding>[]>(() => [
  { key: 'invested', label: 'Você aplicou', widths: [118, 104, 84], optional: true },
  { key: 'value', label: 'Vale hoje', widths: [128, 108, 88] },
  { key: 'result', label: 'Resultado', widths: [128, 112, 94], empty: row => row.state === 'no_price' },
  { key: 'day', label: dayLabel.value, widths: [84, 76, 66], empty: row => row.source.kind !== 'exchange' || row.state === 'no_price' },
  { key: 'weight', label: 'Peso', widths: [70, 62, 54], empty: row => row.weight === null },
])
const tone = (value: number | null) => ({ up: 'text-rise', down: 'text-fall', flat: '' })[toneOf(value) ?? 'flat']
const rateLink = (row: Holding) => ({ path: '/carteira/taxas', query: { papel: row.key } })
</script>

<template>
  <div
    :class="beside ? 'grid grid-cols-[minmax(0,1fr)_20.625rem] items-start gap-7 big:grid-cols-[minmax(0,1fr)_24rem] big:gap-9' : ''"
  >
    <div class="min-w-0">
      <GroupedTable
        v-model:filter="filter"
        label="Seus papéis"
        :columns="COLUMNS"
        :groups="groups"
        :problems="problems"
        :selected="open ? shown?.key : null"
        :compact="beside"
        @select="opened = $event.key"
        @retry="props.holdings.retry($event.key)"
      >
        <template #cell="{ row, column, compact }">
          <MoneyValue
            v-if="column.key === 'invested'"
            :value="row.invested"
            :decimals="2"
            plain
            personal
          />
          <template v-else-if="column.key === 'value'">
            <template v-if="row.state === 'no_price'">
              <b class="font-semibold text-toned">Sem preço</b>
              <span
                v-if="!compact"
                class="block text-sm text-toned"
              >fora do total</span>
            </template>
            <template v-else>
              <MoneyValue
                class="text-[1.03125rem] font-bold"
                :value="row.value"
                :decimals="2"
                plain
                personal
              />
              <span
                v-if="row.state && !compact"
                class="block text-sm text-toned"
              >valor aplicado</span>
            </template>
          </template>
          <template v-else-if="column.key === 'result'">
            <!-- Pelo teclado, a ficha abre com o mesmo atalho. -->
            <span
              v-if="row.state === 'no_rate'"
              class="font-semibold underline underline-offset-3"
              @click.stop="navigateTo(rateLink(row))"
            >{{ compact ? 'Sem taxa' : 'Informar taxa' }}</span>
            <span
              v-else-if="row.result === null"
              class="text-toned"
            >Sem dado</span>
            <span
              v-else
              :class="tone(row.result)"
            >
              <MoneyValue
                :value="row.result"
                :decimals="2"
                plain
                personal
                sign
              />
              <span
                v-if="!compact && row.resultPct !== null"
                class="block text-sm"
              >{{ formatPercent(row.resultPct, 1) }}</span>
            </span>
          </template>
          <ChangeValue
            v-else-if="column.key === 'day'"
            :value="row.day"
          />
          <template v-else>
            {{ formatShare(row.weight) }}
          </template>
        </template>

        <template
          v-if="rows.length > 1"
          #total="{ column }"
        >
          <span v-if="column.key === 'weight'">100%</span>
          <template v-else-if="column.key === 'day'">
            <ChangeValue
              v-if="dayPct !== null"
              :value="dayPct"
            />
          </template>
          <MoneyValue
            v-else-if="column.key !== 'result' || totals.result !== null"
            :class="column.key === 'result' ? tone(totals.result) : ''"
            :value="column.key === 'invested' ? totals.invested : column.key === 'value' ? totals.value : totals.result"
            :sign="column.key === 'result'"
            :decimals="2"
            plain
            personal
          />
        </template>

        <template #mobile="{ row }">
          <template v-if="row.state === 'no_price'">
            <b class="block font-semibold text-toned">Sem preço</b>
            <span class="text-sm text-toned">fora do total</span>
          </template>
          <template v-else>
            <MoneyValue
              class="block text-[1.03125rem] font-bold"
              :value="row.value"
              :decimals="2"
              plain
              personal
            />
            <span
              v-if="row.state === 'no_rate'"
              class="text-sm font-semibold underline underline-offset-3"
              @click.stop="navigateTo(rateLink(row))"
            >Informar taxa</span>
            <span
              v-else-if="row.state"
              class="text-sm text-toned"
            >valor aplicado</span>
            <span
              v-else-if="row.result === null"
              class="text-sm text-toned"
            >Sem dado</span>
            <MoneyValue
              v-else
              class="text-sm"
              :class="tone(row.result)"
              :value="row.result"
              :decimals="2"
              plain
              personal
              sign
            />
          </template>
        </template>

        <template #note>
          <p class="ic-meta mt-3.5 max-w-[45em] max-md:hidden">
            Resultado: valor de hoje menos o que você aplicou, sem contar proventos nem imposto.
            <template v-if="summary?.session_date">
              Em “{{ dayLabel }}”, só o que tem preço de bolsa.
            </template>
            Papel sem taxa conta pelo valor aplicado. Toque em um bloco para ver só aquele tipo.
          </p>
          <p class="ic-meta mt-5 md:hidden">
            Embaixo de cada valor, o resultado em reais desde a compra, sem contar proventos nem imposto.
          </p>
        </template>
      </GroupedTable>
    </div>

    <HoldingDetail
      v-if="shown"
      v-model:open="open"
      class="desk:mt-7"
      :holding="shown"
    />
  </div>
</template>
