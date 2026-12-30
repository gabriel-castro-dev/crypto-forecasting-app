<script setup lang="ts">
import type { InsightRow } from '~/utils/insights'
import type { AsyncStatus } from '~/utils/async-state'
import { asyncView } from '~/utils/async-state'
import { symbolName } from '~/utils/constants'

/** Um ranking de cripto da v3 no Início, até a tela nova entrar. */
const props = withDefaults(defineProps<{
  title: string
  subtitle: string
  rows: readonly InsightRow[]
  status: AsyncStatus
  formatValue?: (row: InsightRow) => string
  valueTone?: (row: InsightRow) => 'up' | 'down' | 'flat' | 'ai' | 'plain'
}>(), {
  formatValue: (row: InsightRow) => String(row.value),
  valueTone: () => 'plain' as const,
})

const emit = defineEmits<{ (e: 'retry'): void }>()

const MOBILE_LIMIT = 2
const expanded = ref(false)

const view = computed(() => asyncView(props.status, props.rows.length > 0))
const visibleRows = computed(() => props.rows.slice(0, 5))

function toneClass(row: InsightRow) {
  return {
    up: 'text-up',
    down: 'text-down',
    flat: 'text-flat',
    ai: 'text-ai',
    plain: 'text-hi',
  }[props.valueTone(row)]
}

const listId = useId()
</script>

<template>
  <section
    class="relative min-w-0"
    :aria-labelledby="`${listId}-title`"
  >
    <h2
      :id="`${listId}-title`"
      class="ic-h2"
    >
      {{ props.title }}
    </h2>
    <p class="mt-1 text-sm text-toned">
      {{ props.subtitle }}
    </p>

    <!-- Linhas -->
    <div class="mt-3">
      <div
        v-if="view === 'loading' || view === 'idle'"
        class="space-y-0"
        role="status"
        aria-busy="true"
      >
        <div
          v-for="i in 4"
          :key="i"
          class="cf-rule flex items-center justify-between gap-4 py-3.5"
        >
          <USkeleton class="h-3.5 w-28" />
          <USkeleton class="h-3.5 w-16" />
        </div>
        <span class="sr-only">Carregando {{ props.title.toLowerCase() }}…</span>
      </div>

      <div
        v-else-if="view === 'error'"
        class="cf-hairline-t flex flex-wrap items-center gap-x-3 gap-y-1 pt-5 text-[14px] text-muted"
        role="alert"
      >
        <span>Não foi possível carregar este ranking.</span>
        <UButton
          variant="link"
          size="xs"
          class="p-0"
          label="Tentar novamente"
          @click="emit('retry')"
        />
      </div>

      <p
        v-else-if="view === 'empty'"
        class="cf-hairline-t max-w-[38ch] pt-5 text-[14px] text-muted"
        role="status"
      >
        Sem dados suficientes para este ranking no snapshot de hoje.
      </p>

      <ol v-else>
        <li
          v-for="(row, i) in visibleRows"
          :key="row.symbol"
          class="cf-rule"
          :class="i >= MOBILE_LIMIT && !expanded ? 'hidden md:block' : ''"
        >
          <NuxtLink
            :to="assetPath('crypto', row.symbol)"
            class="group flex min-h-11 items-center gap-4 py-3 transition-colors hover:bg-[var(--cf-electric)]/6 focus-visible:bg-[var(--cf-electric)]/6"
          >
            <span
              class="num w-4 shrink-0 text-[12px] text-dimmed"
              aria-hidden="true"
            >{{ i + 1 }}</span>
            <span class="min-w-0 flex-1">
              <span
                class="num block truncate text-[15px] tracking-[0.02em] text-hi"
                translate="no"
              >{{ row.symbol }}</span>
              <span class="sr-only">{{ symbolName(row.symbol) ?? row.symbol }}</span>
            </span>
            <span
              class="num shrink-0 text-[15px]"
              :class="toneClass(row)"
            >{{ props.formatValue(row) }}</span>
          </NuxtLink>
        </li>
      </ol>

      <UButton
        v-if="view === 'ready' && visibleRows.length > MOBILE_LIMIT && !expanded"
        class="mt-3 p-0 md:hidden"
        variant="link"
        color="neutral"
        size="sm"
        :label="`Ver top ${visibleRows.length}`"
        trailing-icon="i-lucide-chevron-down"
        @click="expanded = true"
      />
    </div>
  </section>
</template>
