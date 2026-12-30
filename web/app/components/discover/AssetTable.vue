<script setup lang="ts">
import type { AssetListItem, Market } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { ASSET_CLASS_LABEL, assetPath } from '~/utils/assets'
import { NO_DATA, currencyOf } from '~/utils/br-format'
import { VOLATILITY_HELP, VOLATILITY_LABEL } from '~/utils/discover'
import { formatCompact } from '~/utils/format'

/** Lista do Descobrir: tabela no desktop, duas linhas por ativo no celular. */
const props = defineProps<{ market: Market, items: readonly AssetListItem[], caption: string }>()

const currency = computed(() => currencyOf(props.market === 'b3' ? 'BRL' : 'USDT'))
const symbolOf = computed(() => (currency.value === 'BRL' ? 'R$' : 'US$'))
const rows = computed(() => props.items.map(item => ({ item, label: assetLabel(item), to: assetPath(item.market, item.symbol) })))
</script>

<template>
  <div class="ic-panel hidden md:block">
    <table class="ic-table">
      <caption class="sr-only">
        {{ props.caption }}
      </caption>
      <thead>
        <tr>
          <th data-left>
            Ativo
          </th>
          <th
            v-if="props.market === 'b3'"
            data-left
          >
            Tipo
          </th>
          <th>{{ props.market === 'b3' ? 'Preço' : 'Preço em dólar' }}</th>
          <th>{{ props.market === 'b3' ? 'No dia' : 'No último dia fechado' }}</th>
          <th
            data-left
            class="pl-8!"
          >
            Oscilação
            <HelpTip
              term="oscilação"
              :text="VOLATILITY_HELP"
            />
          </th>
          <th>Negociado no dia</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="{ item, label, to } in rows"
          :key="item.symbol"
          class="group relative hover:bg-surface-2"
        >
          <td
            data-left
            class="max-w-[260px]"
          >
            <!-- O link cobre a linha inteira. -->
            <NuxtLink
              :to="to"
              class="block font-semibold after:absolute after:inset-0"
              translate="no"
            >{{ label.code }}</NuxtLink>
            <span class="block truncate text-[0.8125rem] text-toned">{{ label.name }}</span>
          </td>
          <td
            v-if="props.market === 'b3'"
            data-left
            class="text-toned"
          >
            {{ ASSET_CLASS_LABEL[item.asset_class] }}
          </td>
          <td>
            <MoneyValue
              :value="item.close"
              :currency="currency"
            />
          </td>
          <td><ChangeValue :value="item.change_pct" /></td>
          <td
            data-left
            class="pl-8!"
          >
            {{ item.volatility_level ? VOLATILITY_LABEL[item.volatility_level] : NO_DATA }}
          </td>
          <td>{{ item.financial_volume == null ? NO_DATA : `${symbolOf} ${formatCompact(item.financial_volume)}` }}</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="ic-panel md:hidden">
    <AssetRow
      v-for="{ item, label, to } in rows"
      :key="item.symbol"
      :symbol="label.code"
      :name="label.name"
      :to="to"
    >
      <MoneyValue
        :value="item.close"
        :currency="currency"
      />
      <ChangeValue :value="item.change_pct" />
    </AssetRow>
  </div>
</template>
