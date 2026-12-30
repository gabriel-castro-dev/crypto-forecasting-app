<script setup lang="ts">
import type { AssetDetail } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { ASSET_CLASS_LABEL } from '~/utils/assets'
import { currencyOf, dayOf, formatDay } from '~/utils/br-format'
import type { LivePrice } from '~/utils/live-prices'

/** Topo da página do ativo: quem é, quanto vale e de quando é o preço. */
const props = defineProps<{
  asset: AssetDetail
  /** Preço do momento, quando é mais novo que o último fechamento. */
  livePrice?: LivePrice | null
  liveNote?: string | null
}>()

const price = computed(() => props.livePrice?.price ?? props.asset.last_bar?.close)
const change = computed(() => (props.livePrice ? props.livePrice.changePct : props.asset.change_pct))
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
      <template v-if="price != null">
        <p class="ic-value mt-1.5">
          <PriceFlash :value="price">
            <MoneyValue
              :value="price"
              :currency="currencyOf(props.asset.currency)"
            />
          </PriceFlash>
        </p>
        <p
          v-if="!props.livePrice || change != null"
          class="mt-1.5 flex flex-wrap items-center gap-x-2 text-[1.0625rem]"
        >
          <ChangeValue :value="change" />
          <span
            v-if="props.livePrice"
            class="text-toned"
          >{{ props.asset.market === 'crypto' ? 'em 24 horas' : dayOf(props.livePrice.at) === dayOf(new Date()) ? 'hoje' : `no pregão de ${formatDay(props.livePrice.day)}` }}</span>
          <span
            v-else-if="props.asset.market === 'b3' && props.asset.last_bar"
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
          :trade-date="props.asset.last_bar?.trade_date"
          :live-note="props.liveNote"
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
