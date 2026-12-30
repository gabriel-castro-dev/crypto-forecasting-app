<script setup lang="ts">
import type { AssetListItem, Market } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { CLASS_LOOK } from '~/utils/asset-class'
import { assetPath } from '~/utils/assets'
import { NO_DATA, currencyOf } from '~/utils/br-format'
import { compactVolume, VOLATILITY_HELP, VOLATILITY_LABEL } from '~/utils/discover'

/** Lista do Descobrir: tabela no desktop, duas linhas por ativo no celular. */
const props = defineProps<{ market: Market, items: readonly AssetListItem[], caption: string }>()

const currency = computed(() => currencyOf(props.market === 'b3' ? 'BRL' : 'USDT'))
const symbolOf = computed(() => (currency.value === 'BRL' ? 'R$' : 'US$'))
const rows = computed(() => props.items.map(item => ({ item, label: assetLabel(item), to: assetPath(item.market, item.symbol) })))
</script>

<template>
  <div class="hidden md:block">
    <table class="ic-table">
      <caption class="sr-only">
        {{ props.caption }}
      </caption>
      <thead>
        <tr>
          <th
            data-left
            class="wide:w-[24%]"
          >
            Ativo
          </th>
          <th
            v-if="props.market === 'b3'"
            data-left
            class="wide:w-[12%]"
          >
            Tipo
          </th>
          <th class="wide:w-[15%]">
            {{ props.market === 'b3' ? 'Preço' : 'Preço em dólar' }}
          </th>
          <th class="wide:w-[15%]">
            {{ props.market === 'b3' ? 'No dia' : 'No último dia fechado' }}
          </th>
          <th
            data-left
            class="wide:pl-14!"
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
          class="relative transition-colors duration-160 hover:bg-surface-2"
        >
          <td
            data-left
            class="max-w-[16.25rem]"
          >
            <!-- O link cobre a linha inteira. -->
            <NuxtLink
              :to="to"
              class="block font-bold after:absolute after:inset-0"
              translate="no"
            >{{ label.code }}</NuxtLink>
            <span class="block truncate text-sm leading-[1.2] text-toned">{{ label.name }}</span>
          </td>
          <td
            v-if="props.market === 'b3'"
            data-left
          >
            <ClassTag
              class="min-w-[3.625rem]!"
              :asset-class="item.asset_class"
              :code="CLASS_LOOK[item.asset_class].label"
            />
          </td>
          <td>
            <MoneyValue
              :value="item.close"
              :currency="currency"
            />
          </td>
          <td>
            <ChangeValue
              class="font-semibold"
              :value="item.change_pct"
            />
          </td>
          <td
            data-left
            class="wide:pl-14!"
          >
            {{ item.volatility_level ? VOLATILITY_LABEL[item.volatility_level] : NO_DATA }}
          </td>
          <td>{{ item.financial_volume == null ? NO_DATA : `${symbolOf} ${compactVolume(item.financial_volume)}` }}</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="md:hidden">
    <AssetRow
      v-for="{ item, label, to } in rows"
      :key="item.symbol"
      :symbol="label.code"
      :name="label.name"
      :asset-class="props.market === 'b3' ? item.asset_class : undefined"
      :to="to"
    >
      <MoneyValue
        :value="item.close"
        :currency="currency"
      />
      <ChangeValue
        class="font-semibold"
        :value="item.change_pct"
      />
    </AssetRow>
  </div>
</template>
