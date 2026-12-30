<script setup lang="ts">
import type { Position } from '~/types/portfolio'
import { assetName } from '~/utils/asset-name'
import { assetUnit } from '~/utils/asset-label'
import { formatDay, formatShare } from '~/utils/br-format'
import { decimalsOf } from '~/utils/br-number'

/** Ficha de ação, FII, ETF ou BDR. */
const props = defineProps<{ position: Position, weight: number | null }>()
const name = computed(() => assetName(props.position.symbol, props.position.name))
</script>

<template>
  <div class="grid gap-3 pb-3">
    <p
      v-if="name"
      class="text-toned"
    >
      {{ name }}
    </p>
    <p v-if="props.position.price == null">
      O preço chega na manhã depois do próximo pregão. Até lá, este papel fica fora do total.
    </p>
    <dl class="ic-facts">
      <dt>Você tem</dt>
      <dd>
        <PersonalNumber
          :value="props.position.quantity"
          :decimals="decimalsOf(props.position.quantity)"
        /> {{ assetUnit(props.position.asset_class, props.position.quantity) }}
      </dd>
      <dt>Preço médio</dt>
      <dd>
        <MoneyValue
          :value="props.position.average_price"
          personal
        />
      </dd>
      <template v-if="props.position.price != null">
        <dt>Preço{{ props.position.price_date ? ` em ${formatDay(props.position.price_date)}` : '' }}</dt>
        <dd>
          <MoneyValue :value="props.position.price" />
        </dd>
      </template>
      <dt>Você aplicou</dt>
      <dd>
        <MoneyValue
          :value="props.position.invested"
          :decimals="2"
          personal
        />
      </dd>
      <template v-if="props.position.price != null">
        <HoldingResult
          :result="props.position.result"
          :pct="props.position.result_pct"
        />
        <dt>No último pregão</dt>
        <dd><ChangeValue :value="props.position.day_change_pct" /></dd>
      </template>
      <template v-if="props.weight !== null">
        <dt>Peso na carteira</dt>
        <dd>{{ formatShare(props.weight) }}</dd>
      </template>
    </dl>
    <p
      v-if="props.position.has_missing_history"
      class="ic-meta"
    >
      Falta história: há vendas maiores que as compras que conhecemos.
      <NuxtLink
        to="/carteira/importar"
        class="ic-link"
      >Envie um período maior</NuxtLink> para o resultado ficar certo.
    </p>
  </div>
</template>
