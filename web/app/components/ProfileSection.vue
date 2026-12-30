<script setup lang="ts">
const props = defineProps<{ title: string }>()
const id = useId()
</script>

<template>
  <section
    class="grid grid-cols-[minmax(0,1fr)] gap-x-10 gap-y-4 border-t border-line py-6 first-of-type:border-t-0 first-of-type:pt-0 md:grid-cols-[220px_minmax(0,1fr)] md:py-7"
    :aria-labelledby="id"
  >
    <h2
      :id="id"
      class="text-[1.0625rem]"
    >
      {{ props.title }}
    </h2>
    <div class="grid content-start gap-5">
      <slot />
    </div>
  </section>
</template>
