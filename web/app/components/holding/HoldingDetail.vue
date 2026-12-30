<script setup lang="ts">
import { formatDay } from '~/utils/br-format'
import { needsRate, paperRate } from '~/utils/fixed-income'
import type { Holding } from '~/utils/holdings'

/** Ficha de um papel. O miolo muda com o tipo: bolsa, renda fixa ou fundo. */
const props = defineProps<{ holding: Holding }>()
const open = defineModel<boolean>('open', { required: true })

const source = computed(() => props.holding.source)
const note = computed(() => {
  const from = source.value
  if (from.kind === 'exchange') return from.position.price_date ? `preço de ${formatDay(from.position.price_date)}` : 'fora do total até o preço chegar'
  if (props.holding.state) return 'valor aplicado'
  return `valor de ${formatDay(from.kind === 'paper' ? from.paper.value_date : from.fund.value_date)}`
})
const rateLabel = computed(() => {
  const from = source.value
  if (from.kind !== 'paper') return ''
  return paperRate(from.paper) || !needsRate(from.paper) ? 'Corrigir taxa e vencimento' : 'Informar taxa'
})
</script>

<template>
  <DetailPanel
    v-model:open="open"
    :title="props.holding.fullName"
    :asset-class="props.holding.assetClass"
  >
    <template #value>
      <template v-if="props.holding.value === null">
        Sem preço
      </template>
      <MoneyValue
        v-else
        :value="props.holding.value"
        :decimals="2"
        personal
      />
    </template>
    <template #note>
      {{ note }}
    </template>

    <HoldingExchange
      v-if="source.kind === 'exchange'"
      :key="props.holding.key"
      :position="source.position"
      :weight="props.holding.weight"
    />
    <HoldingPaper
      v-else-if="source.kind === 'paper'"
      :key="props.holding.key"
      :paper="source.paper"
      :weight="props.holding.weight"
    />
    <HoldingFund
      v-else
      :key="props.holding.key"
      :fund="source.fund"
      :weight="props.holding.weight"
    />

    <template #actions>
      <template v-if="source.kind === 'exchange'">
        <UButton
          color="neutral"
          variant="outline"
          :to="{ path: `/ativo/b3/${source.position.symbol}` }"
          :label="`Ver a página de ${source.position.symbol}`"
        />
        <UButton
          color="neutral"
          variant="outline"
          :to="{ path: '/carteira/lancar', query: { market: 'b3', symbol: source.position.symbol } }"
          label="Lançar compra ou venda"
        />
      </template>
      <template v-else-if="source.kind === 'paper'">
        <UButton
          :color="rateLabel === 'Informar taxa' ? 'primary' : 'neutral'"
          :variant="rateLabel === 'Informar taxa' ? 'solid' : 'outline'"
          :to="{ path: '/carteira/taxas', query: { papel: source.paper.code } }"
          :label="rateLabel"
        />
        <UButton
          color="neutral"
          variant="outline"
          :to="{ path: '/carteira/lancar', query: { tipo: 'renda-fixa', papel: source.paper.code } }"
          label="Lançar resgate ou aplicação"
        />
      </template>
      <UButton
        v-else
        color="neutral"
        variant="outline"
        :to="{ path: '/carteira/lancar', query: { tipo: 'fundo', fundo: source.fund.key } }"
        label="Lançar resgate ou aplicação"
      />
    </template>
  </DetailPanel>
</template>
