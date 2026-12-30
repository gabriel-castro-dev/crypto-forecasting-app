<script setup lang="ts">
/** Linha de ajuste do Perfil: nome e explicação de um lado, controle do outro. */
const props = withDefaults(defineProps<{ title: string, description?: string, titleId?: string }>(), { description: undefined, titleId: undefined })
</script>

<template>
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div class="min-w-0 flex-[1_1_220px]">
      <p
        :id="props.titleId"
        class="text-[0.9375rem] font-semibold"
      >
        {{ props.title }}
      </p>
      <p
        v-if="props.description"
        class="ic-meta"
      >
        {{ props.description }}
      </p>
    </div>
    <slot />
  </div>
</template>
