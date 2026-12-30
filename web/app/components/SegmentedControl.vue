<script setup lang="ts" generic="V extends string">
import { RadioGroupItem, RadioGroupRoot } from 'reka-ui'

/** Escolha única de 2 a 5 opções; troca na hora. Um Tab entra, ← → trocam. */
const props = withDefaults(defineProps<{
  options: readonly { value: V, label: string }[]
  /** Nome do grupo, sempre: visível fora ou só para leitor de tela. */
  label: string
  /** Ocupa a largura toda, com partes iguais. */
  block?: boolean
  disabled?: boolean
}>(), { block: false, disabled: false })

const model = defineModel<V>({ required: true })
</script>

<template>
  <RadioGroupRoot
    :model-value="model"
    :aria-label="props.label"
    orientation="horizontal"
    :disabled="props.disabled"
    class="max-w-full gap-1 overflow-x-auto rounded-control bg-(--ic-soft) p-1 [scrollbar-width:none]"
    :class="props.block ? 'flex' : 'inline-flex'"
    @update:model-value="model = $event as V"
  >
    <RadioGroupItem
      v-for="option in props.options"
      :key="option.value"
      :value="option.value"
      class="relative inline-flex min-h-10 shrink-0 items-center justify-center rounded-[8px] px-[0.9375rem] -outline-offset-3! text-base font-semibold whitespace-nowrap transition-colors duration-160 after:absolute after:-inset-y-1 after:inset-x-0 not-data-[state=checked]:hover:bg-surface-2-hover data-[state=checked]:bg-sun data-[state=checked]:text-on-sun max-md:px-2.5"
      :class="props.block ? 'min-h-11 grow basis-0 max-md:basis-auto' : ''"
    >
      {{ option.label }}
    </RadioGroupItem>
  </RadioGroupRoot>
</template>
