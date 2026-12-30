<script setup lang="ts">
import type { TextPart } from '~/utils/text-parts'
import { salesHeadline } from '~/utils/sales'

/** Fim da aba Posições: leva às vendas do mês. A frase do mês é um extra; sem ela, a linha continua. */
const sales = usePortfolioSales(ref(null))
const parts = computed<TextPart[]>(() => {
  const data = sales.data.value
  const current = data?.months.find(month => month.month === data.as_of.slice(0, 7))
  return current ? [...salesHeadline(current), '.'] : ['Quanto você vendeu em cada mês e o resultado.']
})
</script>

<template>
  <section class="max-w-[760px]">
    <h2 class="sr-only">
      Suas vendas
    </h2>
    <div class="ic-panel">
      <InfoRow
        to="/carteira/imposto"
        icon="i-lucide-receipt-text"
        title="Vendas e imposto"
        arrow
      >
        <PersonalText :parts="parts" />
      </InfoRow>
    </div>
  </section>
</template>
