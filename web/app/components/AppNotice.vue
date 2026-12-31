<script setup lang="ts">
/**
 * Aviso em três tipos (Design.md, seção 6): `next` é a faixa de próximo passo (no máximo uma por
 * tela), `error` diz o que houve e como resolver, `done` confirma. Botões vão no slot `actions`.
 */
const props = withDefaults(defineProps<{
  kind: 'next' | 'error' | 'done'
  title: string
  description?: string
  icon?: string
}>(), { description: undefined, icon: undefined })

const LOOK = {
  next: { box: 'bg-unread', mark: 'text-default', icon: 'i-ph-clipboard-text-bold', role: undefined },
  error: { box: 'bg-error-soft', mark: 'text-fall', icon: 'i-ph-warning-bold', role: 'alert' },
  done: { box: 'bg-surface-2', mark: 'text-default', icon: 'i-ph-check-circle-bold', role: 'status' },
} as const
const look = computed(() => LOOK[props.kind])
</script>

<template>
  <section
    class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 rounded-panel p-4"
    :class="look.box"
    :role="look.role"
  >
    <UIcon
      :name="props.icon ?? look.icon"
      class="size-[1.375rem]"
      :class="look.mark"
      aria-hidden="true"
    />
    <div>
      <component
        :is="props.kind === 'next' ? 'h2' : 'p'"
        class="ic-h3"
      >
        {{ props.title }}
      </component>
      <div
        v-if="props.description || $slots.default"
        class="mt-0.5 text-toned"
      >
        <slot>{{ props.description }}</slot>
      </div>
      <div
        v-if="$slots.actions"
        class="mt-2.5 flex flex-wrap items-center gap-2"
      >
        <slot name="actions" />
      </div>
    </div>
  </section>
</template>
