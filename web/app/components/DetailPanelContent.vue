<script setup lang="ts">
import { classFill, type WealthClass } from '~/utils/asset-class'

/** Miolo da ficha, igual na coluna e na folha. Use `<DetailPanel>`. */
const props = defineProps<{ title: string, assetClass?: WealthClass | null }>()
const emit = defineEmits<{ close: [] }>()
</script>

<template>
  <div
    class="px-[1.125rem] pt-4 pb-[1.125rem]"
    :class="classFill(props.assetClass)"
  >
    <div class="mb-[1.375rem] flex items-center justify-between gap-3">
      <h2 class="ic-h2-2">
        {{ props.title }}
      </h2>
      <button
        type="button"
        class="-my-2 -mr-3 grid size-11 shrink-0 place-items-center rounded-control outline-current!"
        aria-label="Fechar"
        @click="emit('close')"
      >
        <UIcon
          name="i-ph-x-bold"
          class="size-5"
          aria-hidden="true"
        />
      </button>
    </div>
    <p
      v-if="$slots.value"
      class="text-[2.125rem] leading-[1.1] font-bold"
    >
      <slot name="value" />
    </p>
    <p
      v-if="$slots.note"
      class="text-sm leading-[1.4]"
    >
      <slot name="note" />
    </p>
  </div>
  <div class="px-[1.125rem] pt-[1.125rem]">
    <slot />
  </div>
  <div
    v-if="$slots.actions"
    class="flex flex-wrap gap-2 px-[1.125rem] pt-1.5 pb-[1.125rem]"
  >
    <slot name="actions" />
  </div>
</template>
