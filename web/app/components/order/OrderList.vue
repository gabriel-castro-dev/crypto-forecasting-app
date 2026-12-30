<script setup lang="ts">
import type { Order } from '~/types/orders'
import { assetLabel } from '~/utils/asset-label'
import { currencyOf } from '~/utils/br-format'
import { orderAction, orderLine } from '~/utils/orders'

/** Histórico de ordens. Recebe só simuladas ou só reais; a simulada ganha a borda tracejada. */
const props = withDefaults(defineProps<{ orders: readonly Order[], simulated?: boolean }>(), { simulated: false })
</script>

<template>
  <ul :class="props.simulated ? 'ic-sim' : 'ic-panel'">
    <li
      v-for="order in props.orders"
      :key="order.id"
      class="relative grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-t border-line px-4 py-3.5 first:rounded-t-[14px] first:border-t-0 last:rounded-b-[14px] hover:bg-surface-2 md:px-5"
    >
      <div>
        <!-- A linha inteira abre a ordem; "Já executei" fica por cima. -->
        <NuxtLink
          :to="`/ordens/${order.id}`"
          class="font-semibold after:absolute after:inset-0"
        >
          <span
            v-if="props.simulated"
            class="sr-only"
          >Simulação: </span>{{ orderAction(order) }} <span translate="no">{{ assetLabel(order).code }}</span>
        </NuxtLink>
        <p class="text-sm text-toned">
          {{ orderLine(order) }}
        </p>
        <UButton
          v-if="order.can_mark_executed"
          :to="`/ordens/${order.id}/executada`"
          variant="ghost"
          class="relative z-1 -mb-2 -ml-2.5"
          label="Já executei"
          :aria-label="`Já executei: ${orderAction(order)} ${assetLabel(order).code}`"
        />
      </div>
      <div class="grid justify-items-end gap-1">
        <MoneyValue
          :value="order.total"
          :currency="currencyOf(order.currency)"
          personal
        />
        <OrderStateBadge :state="order.state" />
      </div>
    </li>
  </ul>
</template>
