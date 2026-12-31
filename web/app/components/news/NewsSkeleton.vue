<script setup lang="ts">
/** Manchetes chegando. */
const props = withDefaults(defineProps<{ rows?: number }>(), { rows: 4 })
</script>

<template>
  <div class="grid gap-6 py-3">
    <div
      v-for="i in props.rows"
      :key="i"
      class="grid grid-cols-[3.875rem_minmax(0,1fr)] items-center gap-3.5"
    >
      <USkeleton class="h-14 rounded-control" />
      <div class="grid gap-2">
        <USkeleton class="h-4 w-4/5" />
        <USkeleton class="h-3.5 w-2/5" />
      </div>
    </div>
  </div>
</template>
