<script setup lang="ts">
import type { SalesReminder } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { reminderTitle, REVAR_URL } from '~/utils/sales'

/** Mês fechado com ganho e prazo aberto. Diz o prazo da regra e quem faz a conta, nunca um valor. */
const props = defineProps<{ reminder: SalesReminder }>()
const emit = defineEmits<{ resolved: [] }>()
</script>

<template>
  <AppNotice
    kind="next"
    icon="i-ph-calendar-dots-bold"
    :title="reminderTitle(props.reminder)"
    :description="`Pela regra geral, o prazo de pagamento é ${formatDay(props.reminder.deadline)}. O Investclaro não calcula o imposto: o ReVar, da Receita, faz a conta e emite a guia (DARF).`"
  >
    <template #actions>
      <UButton
        :to="REVAR_URL"
        target="_blank"
        rel="noopener noreferrer"
        trailing-icon="i-ph-arrow-square-out-bold"
      >
        Abrir o ReVar<span class="sr-only">, abre em outra aba</span>
      </UButton>
      <UButton
        variant="ghost"
        label="Já resolvi"
        @click="emit('resolved')"
      />
    </template>
  </AppNotice>
</template>
