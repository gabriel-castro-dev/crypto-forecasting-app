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
  next: { box: 'border-notice-line bg-notice', mark: 'text-notice-text', icon: 'i-lucide-clipboard-list', role: undefined },
  error: { box: 'border-fall-line bg-fall-soft', mark: 'text-fall', icon: 'i-lucide-triangle-alert', role: 'alert' },
  done: { box: 'border-line bg-selected', mark: 'text-default', icon: 'i-lucide-circle-check', role: 'status' },
} as const
const look = computed(() => LOOK[props.kind])
</script>

<template>
  <section
    class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 rounded-panel border p-4"
    :class="look.box"
    :role="look.role"
  >
    <UIcon
      :name="props.icon ?? look.icon"
      class="mt-0.5 size-5"
      :class="look.mark"
      aria-hidden="true"
    />
    <div>
      <component
        :is="props.kind === 'next' ? 'h2' : 'p'"
        class="font-semibold tracking-normal"
      >
        {{ props.title }}
      </component>
      <div
        v-if="props.description || $slots.default"
        class="mt-1 text-[0.9375rem] text-toned"
      >
        <slot>{{ props.description }}</slot>
      </div>
      <div
        v-if="$slots.actions"
        class="mt-3 flex flex-wrap items-center gap-1 md:gap-2"
      >
        <slot name="actions" />
      </div>
    </div>
  </section>
</template>
