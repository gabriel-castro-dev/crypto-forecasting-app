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
    class="max-w-full gap-0.5 overflow-x-auto rounded-control bg-surface-2 p-[3px] [scrollbar-width:none]"
    :class="props.block ? 'flex' : 'inline-flex'"
    @update:model-value="model = $event as V"
  >
    <RadioGroupItem
      v-for="option in props.options"
      :key="option.value"
      :value="option.value"
      class="inline-flex min-h-11 items-center justify-center rounded-option px-3.5 text-sm font-medium whitespace-nowrap text-toned transition-colors duration-160 hover:text-default data-[state=checked]:bg-surface data-[state=checked]:font-semibold data-[state=checked]:text-default data-[state=checked]:inset-ring data-[state=checked]:inset-ring-strong md:min-h-[38px]"
      :class="props.block ? 'flex-1' : ''"
    >
      {{ option.label }}
    </RadioGroupItem>
  </RadioGroupRoot>
</template>
