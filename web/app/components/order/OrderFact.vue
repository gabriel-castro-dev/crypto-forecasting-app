<script setup lang="ts">
const props = withDefaults(defineProps<{
  label: string
  /** O valor que a pessoa precisa ver antes de confirmar. */
  strong?: boolean
}>(), { strong: false })
</script>

<template>
  <div class="flex items-baseline justify-between gap-4 border-t border-line py-2.5 first:border-t-0">
    <dt class="text-[0.9375rem] text-toned">
      {{ props.label }}
      <slot name="help" />
    </dt>
    <dd
      class="num text-right font-semibold"
      :class="props.strong ? 'text-xl font-semibold' : 'text-[0.9375rem]'"
    >
      <slot />
    </dd>
  </div>
</template>
