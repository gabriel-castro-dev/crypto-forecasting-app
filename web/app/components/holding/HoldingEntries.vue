<script setup lang="ts">
import { fullDay } from '~/utils/holdings'

export interface HoldingEntry {
  id: string
  label: string
  date: string
  amount: number | null
  canDelete: boolean
  /** O que dizer antes de apagar. */
  warning?: string
}

/** Lançamentos de um papel fora da bolsa. Apagar pergunta na própria linha. */
const props = defineProps<{ entries: readonly HoldingEntry[], remove: (id: string) => Promise<string | null> }>()

const asking = ref<string | null>(null)
const removing = ref(false)
const problem = ref<string | null>(null)

async function confirm(id: string) {
  removing.value = true
  problem.value = await props.remove(id)
  removing.value = false
  if (!problem.value) asking.value = null
}
</script>

<template>
  <details
    v-if="props.entries.length"
    class="border-t border-line py-1"
  >
    <summary class="min-h-11 cursor-pointer content-center font-semibold">
      Lançamentos ({{ props.entries.length }})
    </summary>
    <ul class="pb-2">
      <li
        v-for="entry in props.entries"
        :key="entry.id"
        class="border-t border-line py-2 first:border-t-0"
      >
        <div class="flex items-center justify-between gap-2">
          <span>
            <span class="block font-semibold">{{ entry.label }}</span>
            <span class="block text-sm text-toned">
              {{ fullDay(entry.date) }}<template v-if="entry.amount !== null">, <MoneyValue
                :value="entry.amount"
                :decimals="2"
                personal
              /></template>
            </span>
          </span>
          <UButton
            v-if="entry.canDelete && asking !== entry.id"
            variant="ghost"
            label="Apagar"
            :aria-label="`Apagar ${entry.label} de ${fullDay(entry.date)}`"
            @click="asking = entry.id; problem = null"
          />
        </div>
        <div
          v-if="asking === entry.id"
          class="mt-1.5 grid gap-2"
          role="group"
          :aria-label="`Apagar ${entry.label}?`"
        >
          <p
            class="text-sm"
            :class="problem ? 'text-fall' : 'text-toned'"
            :role="problem ? 'alert' : undefined"
          >
            {{ problem ?? entry.warning ?? 'Sua carteira é recalculada sem ele.' }}
          </p>
          <div class="flex gap-2">
            <UButton
              color="error"
              variant="outline"
              :loading="removing"
              :label="removing ? 'Apagando…' : 'Apagar mesmo'"
              @click="confirm(entry.id)"
            />
            <UButton
              color="neutral"
              variant="outline"
              :disabled="removing"
              label="Manter"
              @click="asking = null"
            />
          </div>
        </div>
      </li>
    </ul>
  </details>
</template>
