<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { countText, resultRows, ROW_TILE, WARNING_TEXT } from '~/utils/sales'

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
    <ul>
      <template
        v-for="row in rows"
        :key="row.key"
      >
        <SalesRow
          :title="row.label"
          :code="ROW_TILE[row.key].code"
          :asset-class="ROW_TILE[row.key].assetClass"
          :value="row.result"
          signed
        >
          {{ countText(row) }}
        </SalesRow>
        <template v-if="row.lossesUsed > 0">
          <SalesRow
            title="Prejuízo anterior usado"
            code="Abate"
            :value="-row.lossesUsed"
          >
            De meses passados, no mesmo grupo
          </SalesRow>
          <SalesRow
            title="Ganho depois do prejuízo"
            code="Ganho"
            :value="row.gainAfterLosses"
          >
            Não é o valor do imposto
          </SalesRow>
        </template>
      </template>
    </ul>
    <p
      v-for="warning in props.month.warnings"
      :key="warning"
      class="ic-meta mt-2"
    >
      {{ WARNING_TEXT[warning] }}
    </p>
  </section>
</template>
