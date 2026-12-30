<script setup lang="ts">
import type { AssetDetail } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { CLASS_LOOK } from '~/utils/asset-class'
import { closedOn, currencyOf, dayOf, formatDay } from '~/utils/br-format'
import { toneOf } from '~/utils/format'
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
const tone = computed(() => toneOf(change.value == null ? null : Number(change.value.toFixed(2))))
const label = computed(() => assetLabel(props.asset))
// O atraso só é medido na B3.
const behind = props.asset.market === 'b3' ? useMarketDelay() : ref(0)
</script>

<template>
  <div class="flex flex-wrap items-end justify-between gap-5">
    <div class="min-w-0">
      <!-- O h1 da tela já diz o código. -->
      <p class="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-lg">
        <span v-if="label.name">{{ label.name }}</span>
        <ClassTag
          class="min-w-0! px-2.5!"
          :asset-class="props.asset.asset_class"
          :code="CLASS_LOOK[props.asset.asset_class].label"
        />
      </p>
      <template v-if="price != null">
        <p class="ic-value mt-0.5 md:text-[3.75rem]!">
          <PriceFlash :value="price">
            <MoneyValue
              :value="price"
              :currency="currencyOf(props.asset.currency)"
            />
          </PriceFlash>
        </p>
        <p
          v-if="!props.livePrice || change != null"
          class="ic-lead font-bold"
          :class="{ 'text-rise': tone === 'up', 'text-fall': tone === 'down' }"
        >
          <ChangeValue :value="change" />{{ ' ' }}
          <span
            v-if="props.livePrice"
          >{{ props.asset.market === 'crypto' ? 'em 24 horas' : dayOf(props.livePrice.at) === dayOf(new Date()) ? 'hoje' : `no pregão de ${formatDay(props.livePrice.day)}` }}</span>
          <span
            v-else-if="props.asset.market === 'b3' && props.asset.last_bar"
          >{{ behind ? `no pregão de ${formatDay(props.asset.last_bar.trade_date)}` : 'no último pregão' }}</span>
          <span
            v-else
          >no último dia fechado
            <HelpTip
              term="último dia fechado"
              text="Cripto negocia sem parar. Contamos o dia que terminou às 21h de Brasília."
            />
          </span>
        </p>
        <DataDate
          :text="behind || !props.asset.last_bar ? null : closedOn(props.asset.last_bar.trade_date)"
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
