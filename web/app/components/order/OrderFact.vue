<script setup lang="ts">
const props = withDefaults(defineProps<{
  label: string
  /** O valor que a pessoa precisa ver antes de confirmar. */
  strong?: boolean
}>(), { strong: false })
</script>

<template>
  <div
    class="flex items-baseline justify-between gap-4 border-t py-[0.5625rem] first:border-t-0"
    :class="props.strong ? 'border-t-2 border-(--ic-text) text-lg' : 'border-line'"
  >
    <dt :class="props.strong ? 'font-bold' : 'text-toned'">
      {{ props.label }}
      <slot name="help" />
    </dt>
    <dd
      class="num text-right font-semibold"
      :class="props.strong ? 'font-bold' : ''"
    >
      <slot />
    </dd>
  </div>
</template>
