<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { monthName } from '~/utils/next-step'

/** Prejuízo acumulado até o fim do mês que está na tela, por grupo. */
const props = defineProps<{
  month: SalesMonth
  since: string
  /** Alguma venda, de qualquer mês, ficou fora ou tem aviso. */
  mayChange: boolean
}>()

const LABEL = {
  common: { code: 'Bolsa', title: 'Ações, ETFs e BDRs', text: 'Só abate ganho entre eles' },
  fii: { code: 'FIIs', title: 'FIIs', text: 'Só abate ganho em FII' },
} as const
</script>

<template>
  <section>
    <h2 class="ic-h2 mb-3">
      Prejuízo a compensar
      <HelpTip
        term="prejuízo a compensar"
        text="Perda de vendas passadas que pode abater ganho futuro do mesmo grupo. Precisa ter sido informada na declaração."
      />
    </h2>
    <ul>
      <SalesRow
        v-for="group in props.month.groups"
        :key="group.group"
        :title="LABEL[group.group].title"
        :code="LABEL[group.group].code"
        :asset-class="group.group === 'fii' ? 'fii' : 'stock'"
        :value="group.loss_balance"
      >
        {{ LABEL[group.group].text }}
      </SalesRow>
    </ul>
    <p class="ic-meta mt-2">
      <template v-if="props.month.is_closed">
        Saldo no fim de {{ monthName(props.month.month) }}.
      </template>
      Desde {{ formatDay(props.since) }}, seu primeiro lançamento. Prejuízo de antes disso não aparece.
      <template v-if="props.mayChange">
        O saldo pode mudar: há venda fora da conta ou com aviso.
      </template>
    </p>
  </section>
</template>
