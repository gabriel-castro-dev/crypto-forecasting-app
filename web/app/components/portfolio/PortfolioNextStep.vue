<script setup lang="ts">
import { formatDay } from '~/utils/br-format'
import type { NextStep } from '~/utils/next-step'
import { monthName } from '~/utils/next-step'
import { SPLIT_NOUN } from '~/utils/splits'

/** A faixa de próximo passo. A regra que escolhe o passo está em `utils/next-step.ts`. */
const props = defineProps<{ step: Exclude<NextStep, { kind: 'start' }> }>()
const emit = defineEmits<{
  /** "Não mudou": esconde a pergunta por 45 dias. */
  unchanged: []
  /** "Já resolvi", nas vendas com prazo aberto. */
  salesResolved: [month: string]
}>()
</script>

<template>
  <AppNotice
    v-if="props.step.kind === 'sales'"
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
