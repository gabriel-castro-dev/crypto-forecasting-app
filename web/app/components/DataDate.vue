<script setup lang="ts">
import { closingLabel, copyLabel, formatDay, staleLabel, updatedLabel } from '~/utils/br-format'

/**
 * De quando é o número (Design.md, seções 9 e 10). Use uma forma de data:
 * - `trade-date`: fechamento da B3, "Preços do fechamento de ontem, 29/12";
 * - `updated-at`: dado com hora, "Atualizado hoje, 09:00".
 * - `live-note`: preço do momento, texto de `utils/live-prices`. Muda a cada minuto, então o leitor
 *   de tela não o anuncia sozinho;
 * Com `source`, a cópia do aparelho e a falha ao atualizar trocam o texto sozinhas.
 */
const props = defineProps<{
  tradeDate?: string | null
  updatedAt?: string | null
  liveNote?: string | null
  /** A frase inteira, já pronta, quando o valor junta datas diferentes. */
  text?: string | null
  /** Falta um fechamento que já devia ter chegado. */
  stale?: boolean
  sessionsBehind?: number | null
  source?: {
    copy: Ref<{ dataDate: string | null, seenAt: string } | null>
    updateFailed: Ref<boolean>
    refresh: () => Promise<void>
  }
}>()

const copy = computed(() => props.source?.copy.value ?? null)
const failed = computed(() => props.source?.updateFailed.value ?? false)

const label = computed(() => {
  if (props.liveNote) return props.liveNote
  if (copy.value) return copyLabel(copy.value.dataDate, copy.value.seenAt)
  if (props.text) return props.text
  if (props.tradeDate) return props.stale ? staleLabel(props.tradeDate, props.sessionsBehind) : closingLabel(props.tradeDate)
  if (props.updatedAt) {
    return props.stale ? `Dados parados em ${formatDay(props.updatedAt)}. O valor pode ter mudado.` : updatedLabel(props.updatedAt)
  }
  return ''
})
const warning = computed(() => !props.liveNote && !copy.value && !failed.value && props.stale)
const icon = computed(() => {
  if (warning.value || failed.value) return 'i-ph-warning-bold'
  return copy.value ? 'i-ph-arrows-clockwise-bold' : 'i-ph-clock-bold'
})
</script>

<template>
  <p
    v-if="label"
    class="flex items-start gap-1.5"
    :class="warning ? 'text-[0.9375rem] font-semibold text-default' : 'ic-meta'"
    :role="props.liveNote ? undefined : 'status'"
  >
    <UIcon
      v-if="!props.text || copy || failed"
      :name="icon"
      class="mt-0.5 size-4 shrink-0"
      aria-hidden="true"
    />
    <span>
      {{ label }}
      <template v-if="failed">
        Não conseguimos atualizar.
        <button
          type="button"
          class="ic-link"
          @click="props.source?.refresh()"
        >Tentar de novo</button>
      </template>
      <template v-else-if="copy">Atualizando…</template>
    </span>
  </p>
</template>
