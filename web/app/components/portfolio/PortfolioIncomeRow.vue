<script setup lang="ts">
import type { Income } from '~/types/portfolio'
import { assetPath } from '~/utils/assets'
import { formatDay } from '~/utils/br-format'
import { dayAndMonth, incomeAmounts, INCOME_LABEL } from '~/utils/portfolio'

/** Um pagamento anunciado: quando, quanto e até quando é preciso ter o ativo. */
const props = defineProps<{ row: Income }>()
const amounts = computed(() => incomeAmounts(props.row))
const HELP = {
  jcp: 'Juros sobre capital próprio: outra forma de a empresa dividir o lucro. Tem imposto de 17,5%, já descontado antes de cair na sua conta.',
}
</script>

<template>
  <li class="grid grid-cols-[60px_minmax(0,1fr)_auto] gap-x-3 border-t border-line px-4 py-3.5 first:border-t-0 md:px-5">
    <span class="ic-meta leading-6! whitespace-nowrap">{{ props.row.payment_date ? dayAndMonth(props.row.payment_date) : 'Sem data' }}</span>
    <NuxtLink
      :to="assetPath('b3', props.row.symbol)"
      class="justify-self-start font-semibold hover:underline"
      translate="no"
    >
      {{ props.row.symbol }}
    </NuxtLink>
    <MoneyValue
      class="font-semibold"
      :value="amounts.main"
      personal
      :decimals="2"
    />
    <span class="col-span-2 col-start-2 text-sm text-toned">
      <template v-if="props.row.record_date">Ter até {{ formatDay(props.row.record_date) }} · </template>{{ INCOME_LABEL[props.row.kind] }}
      <HelpTip
        v-if="props.row.kind === 'jcp'"
        term="JCP"
        :text="HELP.jcp"
      />
      · Anunciado
    </span>
    <span
      v-if="amounts.beforeTax !== null || amounts.unknownTax"
      class="col-span-2 col-start-2 text-sm text-toned"
    >
      <template v-if="amounts.unknownTax">Valor antes do imposto</template>
      <template v-else><MoneyValue
        :value="amounts.beforeTax"
        personal
        :decimals="2"
      /> antes do imposto</template>
    </span>
  </li>
</template>
