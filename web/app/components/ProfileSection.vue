<script setup lang="ts">
const props = defineProps<{ title: string }>()
const id = useId()
</script>

<template>
  <section
    class="grid grid-cols-[minmax(0,1fr)] gap-x-10 gap-y-4 border-t border-line py-6 first-of-type:border-t-0 first-of-type:pt-0 md:grid-cols-[13.75rem_minmax(0,1fr)] md:py-8"
    :aria-labelledby="id"
  >
    <h2
      :id="id"
      class="ic-h2-2"
    >
      {{ props.title }}
    </h2>
    <div class="grid content-start gap-5">
      <slot />
    </div>
  </section>
</template>
