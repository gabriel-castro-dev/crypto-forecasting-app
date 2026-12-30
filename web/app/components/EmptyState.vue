<script setup lang="ts">
import type { ButtonProps } from '@nuxt/ui'

/** Vazio, sem resultado ou indisponível: o que é, por que está assim e uma ação. */
const props = withDefaults(defineProps<{
  title: string
  description?: string
  icon?: string
  actions?: ButtonProps[]
}>(), { description: '', icon: 'i-lucide-search', actions: () => [] })
</script>

<template>
  <div
    class="flex min-h-[220px] flex-col items-center justify-center gap-2.5 px-6 py-14 text-center"
    role="status"
  >
    <UIcon
      :name="props.icon"
      class="size-5"
      aria-hidden="true"
    />
    <h2 class="ic-h2">
      {{ props.title }}
    </h2>
    <p
      v-if="props.description"
      class="max-w-[46ch] text-toned"
    >
      {{ props.description }}
    </p>
    <div
      v-if="props.actions.length"
      class="flex flex-wrap items-center justify-center gap-3"
    >
      <UButton
        v-for="(action, i) in props.actions"
        :key="i"
        v-bind="action"
      />
    </div>
  </div>
</template>
