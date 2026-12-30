<script setup lang="ts">
import { NuxtLink } from '#components'
import type { RouteLocationRaw } from 'vue-router'
import type { WealthClass } from '~/utils/asset-class'

/**
 * Linha de lista com o quadradinho: data ou código, título, frase e, à direita, o slot `end`.
 * Vai dentro de `<ul>`. `to` abre outra tela; `href`, outra aba. Nos dois, a linha inteira é o link.
 */
const props = withDefaults(defineProps<{
  title: string
  assetClass?: WealthClass | null
  /** `2027-01-22`. Vence `code`. */
  date?: string | null
  code?: string
  to?: RouteLocationRaw
  href?: string | null
  /** O que o leitor de tela diz no link, quando o texto visível não basta. */
  spoken?: string
}>(), { assetClass: null, date: null, code: '', to: undefined, href: null, spoken: undefined })

const link = computed(() => {
  if (props.to) return { 'is': NuxtLink, 'to': props.to, 'aria-label': props.spoken }
  if (props.href) return { 'is': 'a', 'href': props.href, 'target': '_blank', 'rel': 'noopener noreferrer', 'aria-label': props.spoken }
  return { is: 'div' }
})
const clickable = computed(() => !!props.to || !!props.href)
</script>

<template>
  <li class="border-t border-line first:border-t-0">
    <component
      v-bind="link"
      :is="link.is"
      class="grid grid-cols-[3.875rem_minmax(0,1fr)_auto] items-center gap-x-3.5 py-[0.6875rem]"
      :class="clickable ? 'rounded-control -outline-offset-2! transition-colors duration-160 hover:bg-surface-2' : ''"
    >
      <ClassTile
        :asset-class="props.assetClass"
        :date="props.date"
        :code="props.code"
      />
      <div class="min-w-0 wrap-anywhere">
        <h3 class="ic-h3">
          <slot name="title">
            {{ props.title }}
          </slot>
        </h3>
        <div
          v-if="$slots.default"
          class="leading-[1.35] text-pretty text-toned"
        >
          <slot />
        </div>
      </div>
      <div
        v-if="$slots.end"
        class="text-right"
      >
        <slot name="end" />
      </div>
      <UIcon
        v-else-if="props.href"
        name="i-ph-arrow-square-out-bold"
        class="size-5"
        aria-hidden="true"
      />
    </component>
  </li>
</template>
