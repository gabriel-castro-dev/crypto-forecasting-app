<script setup lang="ts">
import type { MarketPayout } from '~/types/news'
import { assetPath } from '~/utils/assets'
import { payoutLine } from '~/utils/market-payouts'

/** Um dividendo anunciado, em `<ul>`: no quadradinho, o dia do pagamento. */
const props = defineProps<{ payout: MarketPayout }>()

const line = computed(() => payoutLine(props.payout))
</script>

<template>
  <li>
    <NuxtLink
      :to="assetPath('b3', props.payout.symbol)"
      class="grid grid-cols-[3.25rem_minmax(0,1fr)_auto] items-center gap-3 rounded-control"
    >
      <ClassTile
        size="sm"
        :asset-class="props.payout.asset_class"
        :date="props.payout.payment_date"
        code="Sem data"
      />
      <span class="min-w-0 leading-[1.35]">
        <span
          class="block font-semibold"
          translate="no"
        >{{ props.payout.symbol }}</span>
        <span class="block text-sm text-pretty text-toned">{{ line.detail }}</span>
      </span>
      <span class="text-right leading-[1.35]">
        <b class="block font-bold whitespace-nowrap">
          <MoneyValue
            v-if="line.receives !== null"
            :value="line.receives"
            personal
            :decimals="2"
          />
          <template v-else>{{ line.perUnit }}</template>
        </b>
        <span class="block text-sm text-toned">{{ line.receives === null ? line.unit : 'você recebe' }}</span>
      </span>
    </NuxtLink>
  </li>
</template>
