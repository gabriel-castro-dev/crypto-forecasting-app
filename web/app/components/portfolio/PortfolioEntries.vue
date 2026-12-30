<script setup lang="ts">
import type { Transaction } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { transactionLabel } from '~/utils/portfolio'
import { isEditable } from '~/utils/transaction-form'
import type { TextPart } from '~/utils/text-parts'

/** O que já foi lançado de um ativo, para corrigir ou excluir. */
const props = defineProps<{ rows: Transaction[], editing: string | null }>()
const emit = defineEmits<{ edit: [row: Transaction], remove: [row: Transaction] }>()

const START = 5
const all = ref(false)
const shown = computed(() => (all.value ? props.rows : props.rows.slice(0, START)))

function detail(row: Transaction): TextPart[] {
  if (row.amount != null) return [{ money: row.amount }]
  return [{ units: row.quantity }, ...(row.price == null ? [] : [' × ', { money: row.price }])]
}
</script>

<template>
  <div>
    <ul class="ic-panel">
      <li
        v-for="row in shown"
        :key="row.id"
        class="flex flex-wrap items-center justify-between gap-x-3 border-t border-line px-4 py-2.5 first:border-t-0"
        :class="row.id === props.editing ? 'bg-surface-2' : ''"
      >
        <span>
          <span class="block font-semibold">{{ transactionLabel(row.kind) }} em {{ formatDay(row.trade_date) }}</span>
          <PersonalText
            class="text-sm text-toned"
            :parts="detail(row)"
          />
        </span>
        <span class="flex">
          <UButton
            v-if="isEditable(row)"
            variant="ghost"
            label="Editar"
            :aria-label="`Editar ${transactionLabel(row.kind)} de ${formatDay(row.trade_date)}`"
            @click="emit('edit', row)"
          />
          <UButton
            v-else
            variant="ghost"
            label="Excluir"
            :aria-label="`Excluir ${transactionLabel(row.kind)} de ${formatDay(row.trade_date)}`"
            @click="emit('remove', row)"
          />
        </span>
      </li>
    </ul>
    <UButton
      v-if="props.rows.length > START"
      variant="ghost"
      class="mt-1 -ml-2.5"
      :aria-expanded="all"
      :label="all ? 'Mostrar menos' : `Mostrar os ${props.rows.length}`"
      @click="all = !all"
    />
  </div>
</template>
