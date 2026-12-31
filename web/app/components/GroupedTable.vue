<script setup lang="ts" generic="Row extends GroupedRow">
import { NuxtLink } from '#components'
import type { WealthClass } from '~/utils/asset-class'
import { columnTemplates, type GroupedColumn, type GroupedRow, type GroupProblem, type RowGroup } from '~/utils/grouped-table'

/**
 * Lista de papéis ao lado do bloco da classe, que é o subtotal. Tocar no bloco mostra só ela. Em
 * largura de celular, o bloco fica em cima e cada papel ocupa duas linhas.
 *
 * Slots: `cell` (`row`, `column`, `compact`), `total` (`column`) e `mobile` (`row`), que é o lado
 * direito da linha no celular.
 */
const props = withDefaults(defineProps<{
  /** Nome da lista: "Seus papéis". */
  label: string
  nameLabel?: string
  columns: readonly GroupedColumn<Row>[]
  groups: readonly RowGroup<Row>[]
  /** Chave da linha com o detalhe aberto. */
  selected?: string | null
  /** Detalhe aberto ao lado. */
  compact?: boolean
  /** Partes que não carregaram, depois das que carregaram. */
  problems?: readonly GroupProblem[]
}>(), { nameLabel: 'Papel', selected: null, compact: false, problems: () => [] })

const emit = defineEmits<{ select: [row: Row], retry: [problem: GroupProblem] }>()
const filter = defineModel<WealthClass | null>('filter', { default: null })

defineSlots<{
  cell: (props: { row: Row, column: GroupedColumn<Row>, compact: boolean }) => unknown
  total?: (props: { column: GroupedColumn<Row> }) => unknown
  mobile: (props: { row: Row }) => unknown
  /** Observação alinhada com os papéis. */
  note?: () => unknown
}>()

const templates = computed(() => columnTemplates(props.columns))
const shown = computed(() => props.groups.filter(group => filter.value === null || group.assetClass === filter.value))
</script>

<template>
  <div
    class="grouped"
    :class="{ compact: props.compact }"
    :style="templates"
  >
    <div
      class="line wide-only text-sm text-toned"
      aria-hidden="true"
    >
      <div class="cells h-7">
        <span class="text-left">{{ props.nameLabel }}</span>
        <span
          v-for="column in props.columns"
          :key="column.key"
          :class="{ optional: column.optional }"
        >{{ column.label }}</span>
      </div>
    </div>

    <div
      role="group"
      :aria-label="props.label"
    >
      <section
        v-for="group in shown"
        :key="group.assetClass"
        class="line group"
      >
        <ClassBlock
          :asset-class="group.assetClass"
          :value="group.value"
          :result="group.result"
          :weight="group.weight"
          :compact="props.compact"
          :pressed="filter === group.assetClass"
          @update:pressed="filter = $event ? group.assetClass : null"
        />
        <ul class="grid min-w-0">
          <li
            v-for="row in group.rows"
            :key="row.key"
            :class="{ selected: row.key === props.selected }"
          >
            <component
              :is="row.to ? NuxtLink : 'button'"
              :to="row.to"
              :type="row.to ? undefined : 'button'"
              class="row cells -outline-offset-3!"
              :aria-current="row.key === props.selected ? 'true' : undefined"
              @click="emit('select', row)"
            >
              <span class="min-w-0 text-left leading-[1.25]">
                <span class="block text-[1.03125rem] font-bold">{{ row.title }}</span>
                <span
                  v-if="row.detail"
                  class="block text-sm leading-[1.25] text-toned"
                >
                  <PersonalText
                    v-if="typeof row.detail !== 'string'"
                    :parts="row.detail"
                  />
                  <template v-else>{{ row.detail }}</template>
                </span>
              </span>
              <span
                v-for="column in props.columns"
                :key="column.key"
                class="wide-only leading-[1.25]"
                :class="{ optional: column.optional }"
              >
                <template v-if="!column.empty?.(row)">
                  <span class="sr-only">{{ column.label }}: </span>
                  <slot
                    name="cell"
                    :row="row"
                    :column="column"
                    :compact="props.compact"
                  />
                </template>
              </span>
              <span class="mobile-only text-right leading-[1.25]">
                <slot
                  name="mobile"
                  :row="row"
                />
              </span>
            </component>
          </li>
        </ul>
      </section>
      <template v-if="filter === null">
        <section
          v-for="problem in props.problems"
          :key="problem.key"
          class="line group"
        >
          <div class="flex flex-col justify-between gap-1 rounded-panel bg-class-none px-[1.125rem] py-3 text-on-class-none md:min-h-28">
            <h2 class="text-xl leading-[1.2] font-bold">
              {{ problem.label }}
            </h2>
            <p class="text-sm">
              {{ problem.status }}
            </p>
          </div>
          <div class="flex flex-wrap items-center justify-between gap-3 px-1 py-3 md:px-3.5">
            <p>{{ problem.text }}</p>
            <UButton
              v-if="problem.canRetry"
              color="neutral"
              variant="outline"
              icon="i-ph-arrows-clockwise-bold"
              label="Tentar de novo"
              :aria-label="`Tentar de novo: ${problem.label}`"
              @click="emit('retry', problem)"
            />
          </div>
        </section>
      </template>
    </div>

    <!-- Com filtro, o total de tudo não é a soma do que está na lista. -->
    <div
      v-if="$slots.total && filter === null"
      class="line wide-only"
    >
      <div class="cells h-[2.875rem] rounded-control bg-surface-2 font-bold">
        <span class="text-left">Total</span>
        <span
          v-for="column in props.columns"
          :key="column.key"
          :class="{ optional: column.optional }"
        >
          <span class="sr-only">{{ column.label }}: </span>
          <slot
            name="total"
            :column="column"
          />
        </span>
      </div>
    </div>
    <div
      v-if="$slots.note"
      class="line note"
    >
      <slot name="note" />
    </div>
  </div>
</template>

<style scoped>
/* A largura que conta é a da lista, não a da janela: o detalhe aberto ao lado a estreita. */
.grouped {
  container-type: inline-size;
}

.group {
  margin-top: 1.25rem;
}

.cells {
  display: grid;
  width: 100%;
  align-items: center;
  text-align: right;
}

.row {
  position: relative;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.75rem;
  height: 100%;
  min-height: 3.875rem;
  padding: 0 0.25rem;
  border-radius: var(--ic-r-m);
  transition: background-color var(--ic-fast);
}

.row:hover {
  background: var(--ic-surface-2);
}

li + li > .row::before {
  position: absolute;
  inset: 0 0.25rem auto;
  height: 1px;
  background: var(--ic-border);
  content: '';
}

.selected > .row {
  background: var(--ic-sun);
  color: var(--ic-on-sun);
}

.selected > .row :deep(*) {
  color: inherit;
}

.selected + li > .row::before,
.selected > .row::before {
  display: none;
}

.wide-only {
  display: none;
}

@container (min-width: 47.5rem) {
  .line {
    display: grid;
    grid-template-columns: 13.5rem minmax(0, 1fr);
    gap: 0.875rem;
  }

  .group {
    margin: 0 0 0.5rem;
  }

  .line > .cells,
  .note > :deep(*) {
    grid-column: 2;
  }

  .cells {
    grid-template-columns: var(--cols-small);
    gap: 0;
    padding: 0 0.625rem;
  }

  .row {
    min-height: 3.5rem;
  }

  li + li > .row::before {
    inset-inline: 0.625rem;
  }

  .wide-only:not(.line) {
    display: block;
  }

  .mobile-only {
    display: none;
  }
}

@container (min-width: 47.5rem) and (max-width: 58.12375rem) {
  .grouped:not(.compact) .optional {
    display: none;
  }
}

@container (min-width: 58.125rem) {
  .cells {
    grid-template-columns: var(--cols-medium);
  }
}

@container (min-width: 76.25rem) {
  .line {
    grid-template-columns: 15.5rem minmax(0, 1fr);
    gap: 1.25rem;
  }

  .cells {
    grid-template-columns: var(--cols-wide);
    padding: 0 0.875rem;
  }

  li + li > .row::before {
    inset-inline: 0.875rem;
  }
}

/* Só existe a partir de `big`: abaixo dele a lista não passa de 78,5rem. */
@container (min-width: 88rem) {
  .line {
    grid-template-columns: 16.75rem minmax(0, 1fr);
  }

  .cells {
    grid-template-columns: var(--cols-big);
  }
}

/* Ao lado do detalhe sobram de 820 a 900 px, e todas as colunas cabem mais juntas. */
@container (min-width: 47.5rem) {
  .compact .line {
    grid-template-columns: 12.25rem minmax(0, 1fr);
    gap: 0.75rem;
  }

  .compact .cells {
    grid-template-columns: var(--cols-compact);
    padding: 0 0.625rem;
  }

  .compact li + li > .row::before {
    inset-inline: 0.625rem;
  }
}

/* O mesmo em `big`: abaixo dele, a lista ao lado do detalhe não passa de 57rem. */
@container (min-width: 60rem) {
  .compact .line {
    grid-template-columns: 14rem minmax(0, 1fr);
    gap: 1rem;
  }

  .compact .cells {
    grid-template-columns: var(--cols-medium);
  }
}
</style>
