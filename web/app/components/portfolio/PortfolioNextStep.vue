<script setup lang="ts">
import type { NextStep } from '~/utils/next-step'
import { monthName } from '~/utils/next-step'

/** A faixa de próximo passo. A regra que escolhe o passo está em `utils/next-step.ts`. */
const props = defineProps<{ step: Exclude<NextStep, { kind: 'start' }> }>()
const emit = defineEmits<{
  /** "Não mudou": esconde a pergunta por 45 dias. */
  unchanged: []
}>()
</script>

<template>
  <!-- Os passos de ordem (`order`, `expired-order`) ganham texto e botões na fase 5. -->
  <AppNotice
    v-if="props.step.kind === 'unrecognized'"
    kind="next"
    icon="i-lucide-circle-question-mark"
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
    v-else-if="props.step.kind === 'difference'"
    kind="next"
    icon="i-lucide-scale"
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
    icon="i-lucide-refresh-cw"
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
