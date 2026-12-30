<script setup lang="ts">
import { formatDay, formatMoney } from '~/utils/br-format'
import { formatUnits } from '~/utils/br-number'
import type { NextStep } from '~/utils/next-step'
import { monthName } from '~/utils/next-step'
import { SPLIT_NOUN } from '~/utils/splits'

/** A faixa de próximo passo. A regra que escolhe o passo está em `utils/next-step.ts`. */
const props = withDefaults(defineProps<{
  step: Exclude<NextStep, { kind: 'start' }>
  /** Gravando "Não executei". */
  answering?: boolean
  problem?: string | null
}>(), { answering: false, problem: null })
const emit = defineEmits<{
  /** "Não executei", na ordem vencida. */
  notExecuted: [orderId: string]
  /** "Não mudou": esconde a pergunta por 45 dias. */
  unchanged: []
  /** "Já resolvi", nas vendas com prazo aberto. */
  salesResolved: [month: string]
}>()

const order = computed(() => (props.step.kind === 'order' || props.step.kind === 'expired-order' ? props.step.order : null))
const orderText = computed(() => {
  if (!order.value) return ''
  const { side, quantity, symbol, limit_price: limit, confirmed_at: at } = order.value
  const price = limit == null ? '' : ` por ${side === 'buy' ? 'até' : 'pelo menos'} ${formatMoney(limit)}`
  return `${side === 'buy' ? 'Compra' : 'Venda'} de ${formatUnits(quantity)} ${symbol}${price}, preparada em ${formatDay(at)}.`
})
</script>

<template>
  <AppNotice
    v-if="order"
    kind="next"
    :title="props.step.kind === 'order' ? 'Você já executou esta ordem?' : 'Esta ordem venceu. Você chegou a executar?'"
  >
    {{ orderText }}
    <span
      v-if="props.problem"
      class="mt-1 block text-fall"
      role="alert"
    >{{ props.problem }}</span>
    <template #actions>
      <UButton
        :to="`/ordens/${order.id}/executada`"
        label="Já executei"
      />
      <UButton
        v-if="props.step.kind === 'order'"
        :to="`/ordens/${order.id}`"
        variant="ghost"
        label="Ver ordem"
      />
      <UButton
        v-else
        variant="ghost"
        :loading="props.answering"
        :label="props.answering ? 'Salvando…' : 'Não executei'"
        @click="emit('notExecuted', order.id)"
      />
    </template>
  </AppNotice>

  <AppNotice
    v-else-if="props.step.kind === 'sales'"
    kind="next"
    icon="i-ph-calendar-dots-bold"
    :title="`Suas vendas de ${monthName(props.step.month)} tiveram ganho`"
    :description="`Pela regra geral, o prazo de pagamento é ${formatDay(props.step.deadline)}. O cálculo do imposto é feito no ReVar, da Receita.`"
  >
    <template #actions>
      <UButton
        :to="{ path: '/carteira/imposto', query: { mes: props.step.month } }"
        label="Ver vendas"
      />
      <UButton
        variant="ghost"
        label="Já resolvi"
        @click="emit('salesResolved', props.step.month)"
      />
    </template>
  </AppNotice>

  <AppNotice
    v-else-if="props.step.kind === 'unrecognized'"
    kind="next"
    icon="i-ph-question-bold"
    :title="props.step.items.length === 1 ? 'Um ativo precisa de você' : `${props.step.items.length} ativos precisam de você`"
  >
    Não reconhecemos o código <b translate="no">{{ props.step.items[0]?.source_symbol }}</b><template v-if="props.step.items.length > 1">
      e mais {{ props.step.items.length - 1 }}
    </template>. Diga qual é o código atual para ele entrar na conta.
    <template #actions>
      <UButton
        to="/carteira/conferir"
        label="Resolver"
      />
    </template>
  </AppNotice>

  <AppNotice
    v-else-if="props.step.kind === 'split'"
    kind="next"
    icon="i-ph-scales-bold"
    :title="props.step.items.length === 1 ? `O valor de ${props.step.items[0]!.symbol} pode estar errado` : `O valor de ${props.step.items.length} ativos pode estar errado`"
  >
    <b translate="no">{{ props.step.items[0]!.symbol }}</b> teve {{ SPLIT_NOUN[props.step.items[0]!.kind] }} em {{ formatDay(props.step.items[0]!.ex_date) }}
    que não está na sua carteira. O valor pode estar errado até você importar o arquivo da B3 de novo ou lançar o ajuste.
    <template #actions>
      <UButton
        to="/carteira/conferir"
        label="Conferir"
      />
      <UButton
        to="/carteira/importar"
        variant="ghost"
        label="Importar da B3"
      />
    </template>
  </AppNotice>

  <AppNotice
    v-else-if="props.step.kind === 'difference'"
    kind="next"
    icon="i-ph-scales-bold"
    :title="props.step.items.length === 1 ? 'Uma quantidade não bate' : `${props.step.items.length} quantidades não batem`"
  >
    <b translate="no">{{ props.step.items[0]?.symbol }}</b>: calculamos
    <PersonalText :parts="[{ units: props.step.items[0]!.computed_quantity }]" />, a B3 informa
    <PersonalText :parts="[{ units: props.step.items[0]!.reported_quantity }]" />.
    <template #actions>
      <UButton
        to="/carteira/conferir"
        label="Conferir"
      />
    </template>
  </AppNotice>

  <AppNotice
    v-else-if="props.step.kind === 'outdated'"
    kind="next"
    icon="i-ph-arrows-clockwise-bold"
    :title="`Sua carteira mudou desde ${monthName(props.step.since)}?`"
    description="Seu último lançamento tem mais de 45 dias."
  >
    <template #actions>
      <UButton
        to="/carteira/importar"
        label="Atualizar carteira"
      />
      <UButton
        variant="ghost"
        label="Não mudou"
        @click="emit('unchanged')"
      />
    </template>
  </AppNotice>
</template>
