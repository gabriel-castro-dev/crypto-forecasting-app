<script setup lang="ts">
import { NuxtLink } from '#components'
import type { RouteLocationRaw } from 'vue-router'
import type { WealthClass } from '~/utils/asset-class'

/**
 * Linha de lista com quadradinho: data ou código, título, explicação e, à direita, o valor. Vai
 * dentro de `<ul>`. Com `to` ou `button`, a linha inteira é tocável.
 */
const props = withDefaults(defineProps<{
  title: string
  assetClass?: WealthClass | null
  /** Vence `code` no quadradinho. */
  date?: string | null
  code?: string
  to?: RouteLocationRaw
  button?: boolean
  /** O título é código de papel. */
  isCode?: boolean
}>(), { assetClass: null, date: null, code: '', to: undefined, button: false, isCode: false })

const emit = defineEmits<{ select: [] }>()
defineSlots<{ default?: () => unknown, value?: () => unknown }>()
const isAction = computed(() => props.button || !!props.to)
</script>

<template>
  <li class="border-t border-line first:border-t-0">
    <component
      :is="props.to ? NuxtLink : props.button ? 'button' : 'div'"
      :to="props.to"
      :type="props.button ? 'button' : undefined"
      class="grid w-full items-center gap-3.5 py-[11px] text-left"
      :class="[$slots.value ? 'grid-cols-[62px_minmax(0,1fr)_auto]' : 'grid-cols-[62px_minmax(0,1fr)]', isAction ? 'rounded-control transition-colors duration-160 hover:bg-surface-2' : '']"
      @click="isAction && emit('select')"
    >
      <ClassTile
        :asset-class="props.assetClass"
        :date="props.date"
        :code="props.code"
      />
      <span class="min-w-0">
        <span
          class="ic-h3 block wrap-anywhere"
          :translate="props.isCode ? 'no' : undefined"
        >{{ props.title }}</span>
        <span
          v-if="$slots.default"
          class="block text-base leading-[1.3] text-toned"
        ><slot /></span>
      </span>
      <span
        v-if="$slots.value"
        class="text-right max-md:max-w-[36vw] text-[1.0625rem] font-semibold"
      ><slot name="value" /></span>
    </component>
  </li>
</template>
