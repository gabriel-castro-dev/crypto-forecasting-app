<script setup lang="ts">
import type { Order } from '~/types/orders'
import { decimalsOf, formatUnits } from '~/utils/br-number'
import { orderPrice, plainNumber, sideVerb } from '~/utils/orders'

/**
 * O que digitar na corretora. 150 ações são duas ordens: 100 no código normal e 50 no
 * fracionário, que termina em F. O que muda vem separado; o resto é igual nas duas.
 */
const props = defineProps<{ order: Order }>()
const split = computed(() => props.order.broker_lots.length > 1)
const day = (value: string) => value.split('-').reverse().join('/')
</script>

<template>
  <div class="grid gap-5">
    <p class="max-w-[60ch] text-toned">
      <template v-if="split">
        Na corretora são <b class="text-default">duas ordens</b>: lote de 100 e fracionário têm códigos diferentes. Digite uma, depois a outra.
      </template>
      <template v-else>
        Abra o app da sua corretora e digite estes dados.<template v-if="props.order.lot_kind === 'fractional'">
          O código termina em F porque a compra é de menos de 100 ações.
        </template>
      </template>
    </p>

    <section
      v-for="(lot, i) in props.order.broker_lots"
      :key="lot.symbol"
      class="ic-block py-1.5"
    >
      <h2
        v-if="split"
        class="ic-h3 px-[1.375rem] pt-3 pb-1"
      >
        {{ i + 1 }}ª ordem
      </h2>
      <OrderCopyRow
        v-if="!split"
        label="Operação"
        :value="sideVerb(props.order.side)"
      />
      <OrderCopyRow
        label="Código"
        :value="lot.symbol"
        :copy="lot.symbol"
        :of="split ? ` da ${i + 1}ª ordem` : ''"
      />
      <OrderCopyRow
        label="Quantidade"
        :value="formatUnits(lot.quantity)"
        :copy="plainNumber(lot.quantity)"
        :of="split ? ` da ${i + 1}ª ordem` : ''"
      />
      <template v-if="!split">
        <OrderCopyRow
          label="Tipo"
          :value="props.order.order_type === 'limit' ? 'Limitada' : 'A mercado'"
        />
        <OrderCopyRow
          v-if="props.order.limit_price != null"
          label="Preço"
          :value="orderPrice(props.order, props.order.limit_price)"
          :copy="plainNumber(props.order.limit_price, decimalsOf(props.order.limit_price, 2))"
        />
        <OrderCopyRow
          label="Validade"
          :value="day(props.order.valid_until)"
        />
      </template>
    </section>

    <section
      v-if="split"
      class="ic-block py-1.5"
    >
      <h2 class="ic-h3 px-[1.375rem] pt-3 pb-1">
        Igual nas duas
      </h2>
      <OrderCopyRow
        label="Operação"
        :value="sideVerb(props.order.side)"
      />
      <OrderCopyRow
        label="Tipo"
        :value="props.order.order_type === 'limit' ? 'Limitada' : 'A mercado'"
      />
      <OrderCopyRow
        v-if="props.order.limit_price != null"
        label="Preço"
        :value="orderPrice(props.order, props.order.limit_price)"
        :copy="plainNumber(props.order.limit_price, decimalsOf(props.order.limit_price, 2))"
      />
      <OrderCopyRow
        label="Validade"
        :value="day(props.order.valid_until)"
      />
    </section>
  </div>
</template>
