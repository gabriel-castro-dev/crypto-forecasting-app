<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { countText, resultRows, WARNING_TEXT } from '~/utils/sales'

/** Resultado do mês, uma linha por conta que teve venda, e o que pode mudar esse número. */
const props = defineProps<{ month: SalesMonth }>()
const rows = computed(() => resultRows(props.month))
</script>

<template>
  <section v-if="rows.length">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
      <h2 class="ic-h2">
        Resultado do mês
      </h2>
      <UBadge
        v-if="!props.month.is_complete"
        color="neutral"
        variant="outline"
        icon="i-ph-info-bold"
        label="Conta parcial"
      />
    </div>
    <div class="ic-panel">
      <template
        v-for="row in rows"
        :key="row.key"
      >
        <SalesRow
          :title="row.label"
          :value="row.result"
          signed
        >
          {{ countText(row) }}
        </SalesRow>
        <template v-if="row.lossesUsed > 0">
          <SalesRow
            title="Prejuízo anterior usado"
            :value="-row.lossesUsed"
          >
            De meses passados, no mesmo grupo
          </SalesRow>
          <SalesRow
            title="Ganho depois do prejuízo"
            :value="row.gainAfterLosses"
          >
            Não é o valor do imposto
          </SalesRow>
        </template>
      </template>
    </div>
    <p
      v-for="warning in props.month.warnings"
      :key="warning"
      class="ic-meta mt-2"
    >
      {{ WARNING_TEXT[warning] }}
    </p>
  </section>
</template>
