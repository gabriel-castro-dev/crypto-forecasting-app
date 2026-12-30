<script setup lang="ts">
import type { AssetDetail } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { ASSET_CLASS_LABEL } from '~/utils/assets'
import { currencyOf, formatDay } from '~/utils/br-format'

/** Topo da página do ativo: quem é, quanto vale e de quando é o preço. */
const props = defineProps<{ asset: AssetDetail }>()

const label = computed(() => assetLabel(props.asset))
// O atraso só é medido na B3.
const behind = props.asset.market === 'b3' ? useMarketDelay() : ref(0)
</script>

<template>
  <div class="flex flex-wrap items-end justify-between gap-5">
    <div class="min-w-0">
      <p class="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-toned">
        <!-- O h1 da tela já diz o código ao leitor de tela; no celular ele está na barra do topo. -->
        <span
          class="ic-h1 hidden text-default md:inline"
          aria-hidden="true"
          translate="no"
        >{{ label.code }}</span>
        <span v-if="label.name">{{ label.name }}</span>
        <UBadge
          color="neutral"
          variant="outline"
          :label="ASSET_CLASS_LABEL[props.asset.asset_class]"
        />
      </p>
      <template v-if="props.asset.last_bar">
        <p class="ic-value mt-1.5">
          <MoneyValue
            :value="props.asset.last_bar.close"
            :currency="currencyOf(props.asset.currency)"
          />
        </p>
        <p class="mt-1.5 flex flex-wrap items-center gap-x-2 text-[1.0625rem]">
          <ChangeValue :value="props.asset.change_pct" />
          <span
            v-if="props.asset.market === 'b3'"
            class="text-toned"
          >{{ behind ? `no pregão de ${formatDay(props.asset.last_bar.trade_date)}` : 'no último pregão' }}</span>
          <span
            v-else
            class="text-toned"
          >no último dia fechado
            <HelpTip
              term="último dia fechado"
              text="Cripto negocia sem parar. Contamos o dia que terminou às 21h de Brasília."
            />
          </span>
        </p>
        <DataDate
          class="mt-2"
          :trade-date="props.asset.last_bar.trade_date"
          :stale="behind > 0"
          :sessions-behind="behind"
        />
      </template>
      <p
        v-else
        class="mt-2 text-toned"
      >
        Ainda não há preço para este ativo.
      </p>
    </div>
    <AssetOrderActions
      :market="props.asset.market"
      :symbol="props.asset.symbol"
    />
  </div>
</template>
