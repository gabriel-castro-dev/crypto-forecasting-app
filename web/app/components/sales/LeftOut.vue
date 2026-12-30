<script setup lang="ts">
import type { SaleLeftOut } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { leftOutNote, leftOutReason } from '~/utils/sales'

/** Vendas sem resultado calculado: qual, quanto e por quê. */
const props = defineProps<{ sales: readonly SaleLeftOut[] }>()
const rows = computed(() => props.sales.map(sale => ({ ...sale, ...leftOutReason(sale) })))
const note = computed(() => leftOutNote(props.sales))
</script>

<template>
  <section>
    <h2 class="ic-h2 mb-3">
      Ficou fora da conta
    </h2>
    <div class="ic-panel">
      <SalesRow
        v-for="(sale, i) in rows"
        :key="i"
        :title="`${sale.symbol}, vendida em ${formatDay(sale.trade_date)}`"
        :value="sale.amount"
      >
        {{ sale.text }}
        <NuxtLink
          v-if="sale.action"
          :to="sale.action.to"
          class="ic-link"
        >{{ sale.action.label }}</NuxtLink>
        <HelpTip
          v-if="sale.reason === 'possible_day_trade'"
          term="day trade"
          text="Compra e venda do mesmo ativo no mesmo dia. Tem regra própria, que o app não calcula."
        />
      </SalesRow>
    </div>
    <p
      v-if="note"
      class="ic-meta mt-2"
    >
      {{ note }}
    </p>
  </section>
</template>
