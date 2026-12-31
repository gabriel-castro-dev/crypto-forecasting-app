<script setup lang="ts">
import { formatShare } from '~/utils/br-format'

/** Pesos em barras, do maior para o menor. A cor só acompanha o nome escrito ao lado. */
const props = defineProps<{ rows: readonly { label: string, weight: number, fill?: string }[] }>()
const biggest = computed(() => Math.max(...props.rows.map(row => row.weight), 0) || 1)
</script>

<template>
  <dl class="grid gap-3">
    <div
      v-for="row in props.rows"
      :key="row.label"
      class="grid grid-cols-[7.25rem_minmax(0,1fr)_3.5rem] items-center gap-3.5 leading-[1.2]"
    >
      <dt class="min-w-0 hyphens-auto">
        {{ row.label }}
      </dt>
      <dd aria-hidden="true">
        <span
          class="block h-[1.1875rem] min-w-1 rounded-r-option"
          :class="row.fill ?? 'bg-(--ic-line-2)'"
          :style="{ width: `${row.weight / biggest * 100}%` }"
        />
      </dd>
      <dd class="num text-right font-semibold">
        {{ formatShare(row.weight) }}
      </dd>
    </div>
  </dl>
</template>
