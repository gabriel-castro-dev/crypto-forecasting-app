<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

/** Abas que são links (`?aba=`): Tab e Enter, e o endereço guarda onde a pessoa está. */
const props = defineProps<{
  label: string
  items: readonly { label: string, to: RouteLocationRaw, active: boolean }[]
}>()

const bar = useTemplateRef<HTMLElement>('bar')
/** No celular as abas não cabem: a atual fica à vista. Só a faixa rola, nunca a página. */
function showActive() {
  const tab = bar.value?.querySelector<HTMLElement>('[aria-current]')
  if (tab) bar.value!.scrollLeft = tab.offsetLeft - (bar.value!.clientWidth - tab.offsetWidth) / 2
}
onMounted(showActive)
watch(() => props.items.findIndex(item => item.active), showActive, { flush: 'post' })
</script>

<template>
  <!-- O respiro de 5 px é do anel de foco, que a rolagem cortaria. -->
  <nav
    ref="bar"
    :aria-label="props.label"
    class="relative -mx-4 mt-[0.8125rem] mb-[0.5625rem] flex gap-1.5 overflow-x-auto px-4 py-[0.3125rem] [scrollbar-width:none] md:-mx-[0.3125rem] md:px-[0.3125rem]"
  >
    <NuxtLink
      v-for="item in props.items"
      :key="item.label"
      :to="item.to"
      class="flex h-11 shrink-0 items-center rounded-control px-[0.8125rem] font-semibold whitespace-nowrap md:px-4"
      :class="item.active ? 'bg-sun text-on-sun' : 'hover:bg-surface-2'"
      :aria-current="item.active ? 'page' : undefined"
    >
      {{ item.label }}
    </NuxtLink>
  </nav>
</template>
