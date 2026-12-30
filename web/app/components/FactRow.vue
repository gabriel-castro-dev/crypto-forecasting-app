<script setup lang="ts">
/** Linha de lista dentro de `ic-panel`: ícone, fato e explicação. */
const props = defineProps<{ icon: string, title: string, text: string }>()
</script>

<template>
  <li class="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3.5 border-t border-line px-4 py-3.5 first:border-t-0 md:px-5">
    <span class="grid size-9 place-items-center rounded-control bg-surface-2 text-toned">
      <UIcon
        :name="props.icon"
        class="size-5"
        aria-hidden="true"
      />
    </span>
    <span class="min-w-0">
      <span class="block font-[550]">{{ props.title }}</span>
      <span class="block text-sm text-toned">{{ props.text }}</span>
    </span>
  </li>
</template>
