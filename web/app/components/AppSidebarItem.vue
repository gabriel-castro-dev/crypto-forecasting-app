<script setup lang="ts">
import { NuxtLink } from '#components'

/** Linha da barra lateral: link com `to`, botão sem. Recolhida, o nome vira dica. */
const props = withDefaults(defineProps<{
  icon: string
  label: string
  to?: string
  /** Nome falado, quando o texto visível não diz o que é. */
  hint?: string
  active?: boolean
  compact?: boolean
}>(), { to: undefined, hint: undefined, active: false, compact: false })
</script>

<template>
  <UTooltip
    :text="props.hint && props.hint !== props.label ? `${props.hint}: ${props.label}` : props.label"
    :disabled="!props.compact"
    :content="{ side: 'right' }"
    :delay-duration="150"
  >
    <component
      :is="props.to ? NuxtLink : 'button'"
      :to="props.to"
      :type="props.to ? undefined : 'button'"
      class="flex min-h-11 w-full items-center gap-3 rounded-control text-left text-[0.9375rem] transition-colors duration-160"
      :class="[
        props.active ? 'bg-selected font-semibold text-default' : 'font-medium text-toned hover:bg-surface-2 hover:text-default',
        props.compact ? 'justify-center' : 'px-3',
      ]"
      :aria-current="props.active ? 'page' : undefined"
      :aria-label="props.hint ? `${props.hint}: ${props.label}` : (props.compact ? props.label : undefined)"
    >
      <UIcon
        :name="props.icon"
        class="size-5 shrink-0"
        aria-hidden="true"
      />
      <span
        v-if="!props.compact"
        class="truncate"
      >{{ props.label }}</span>
    </component>
  </UTooltip>
</template>
