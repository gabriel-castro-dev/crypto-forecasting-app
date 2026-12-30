<script setup lang="ts">
import type { Order } from '~/types/orders'
import { assetLabel } from '~/utils/asset-label'
import { currencyOf } from '~/utils/br-format'
import { orderAction, orderDay, orderLine } from '~/utils/orders'

/** Lista de ordens. Recebe só simuladas ou só reais; a simulada ganha a borda tracejada. */
const props = withDefaults(defineProps<{ orders: readonly Order[], simulated?: boolean }>(), { simulated: false })
</script>

<template>
  <ul :class="props.simulated ? 'ic-sim px-3 py-1 md:px-5' : ''">
    <TileRow
      v-for="order in props.orders"
      :key="order.id"
      class="relative hover:bg-surface-2"
      :asset-class="order.asset_class"
      :date="orderDay(order)"
      :title="orderAction(order)"
    >
      <template #title>
        <!-- A linha inteira abre a ordem; "Já executei" fica por cima. -->
        <NuxtLink
          :to="`/ordens/${order.id}`"
          class="after:absolute after:inset-0"
        >
          <span
            v-if="props.simulated"
            class="sr-only"
          >Simulação: </span>{{ orderAction(order) }} <span translate="no">{{ assetLabel(order).code }}</span>
        </NuxtLink>
      </template>
      {{ orderLine(order) }}{{ order.can_mark_executed ? '.' : '' }}
      <template v-if="order.can_mark_executed">
        <NuxtLink
          :to="`/ordens/${order.id}/executada`"
          class="ic-link relative z-1 text-default after:absolute after:-inset-x-1 after:-inset-y-2.5"
          :aria-label="`Já executei: ${orderAction(order)} ${assetLabel(order).code}`"
        >Já executei</NuxtLink>
      </template>
      <template #end>
        <MoneyValue
          class="block text-[1.0625rem] font-bold"
          :value="order.total"
          :currency="currencyOf(order.currency)"
          personal
        />
        <OrderStateBadge :state="order.state" />
      </template>
    </TileRow>
  </ul>
</template>
