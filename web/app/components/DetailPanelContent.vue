<script setup lang="ts">
import { classFill, type WealthClass } from '~/utils/asset-class'

/** Miolo da ficha, igual na coluna e na folha. Use `<DetailPanel>`. */
const props = defineProps<{ title: string, assetClass?: WealthClass | null }>()
const emit = defineEmits<{ close: [] }>()
</script>

<template>
  <div
    class="px-[18px] pt-4 pb-[18px]"
    :class="classFill(props.assetClass)"
  >
    <div class="mb-[22px] flex items-center justify-between gap-3">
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
  <div class="px-[18px] pt-[18px]">
    <slot />
  </div>
  <div
    v-if="$slots.actions"
    class="flex flex-wrap gap-2 px-[18px] pt-1.5 pb-[18px]"
  >
    <slot name="actions" />
  </div>
</template>
