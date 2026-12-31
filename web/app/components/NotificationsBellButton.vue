<script setup lang="ts">
import { badgeText } from '~/utils/notifications'

/** Botão do sino, separado para servir de gatilho do painel e da folha. */
const props = withDefaults(defineProps<{ unread: number, open?: boolean }>(), { open: false })

const badge = computed(() => badgeText(props.unread))
const name = computed(() => (props.unread ? `Avisos, ${props.unread} ${props.unread === 1 ? 'novo' : 'novos'}` : 'Avisos'))
</script>

<template>
  <button
    type="button"
    class="relative grid size-12 shrink-0 place-items-center rounded-control transition-colors duration-160"
    :class="props.open ? 'bg-sun text-on-sun' : 'bg-surface-2 hover:bg-surface-2-hover'"
    :aria-label="name"
  >
    <UIcon
      :name="props.open ? 'i-ph-bell-fill' : 'i-ph-bell-bold'"
      class="size-[1.375rem]"
      aria-hidden="true"
    />
    <span
      v-if="badge"
      class="absolute -top-1.5 -right-1.5 h-[1.4375rem] min-w-[1.4375rem] rounded-option bg-class-stock px-1 text-center text-xs leading-[1.4375rem] font-bold text-on-class-stock"
      aria-hidden="true"
    >{{ badge }}</span>
  </button>
</template>
