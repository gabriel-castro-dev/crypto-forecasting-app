<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

/** Abas que são links (`?aba=`): Tab e Enter, e o endereço guarda onde a pessoa está. */
const props = defineProps<{
  label: string
  items: readonly { label: string, to: RouteLocationRaw, active: boolean }[]
}>()

const nav = useTemplateRef<HTMLElement>('nav')
/** No celular as abas rolam para o lado: a aberta não pode ficar escondida. */
function showActive() {
  const tab = nav.value?.querySelector<HTMLElement>('[aria-current="page"]')
  if (nav.value && tab) nav.value.scrollLeft = tab.offsetLeft - nav.value.offsetLeft - (nav.value.clientWidth - tab.offsetWidth) / 2
}
onMounted(showActive)
watch(() => props.items.findIndex(item => item.active), showActive, { flush: 'post' })
</script>

<template>
  <!-- O respiro de 5 px é do anel de foco, que a rolagem cortaria. -->
  <nav
    ref="nav"
    :aria-label="props.label"
    class="-mx-4 mt-[13px] mb-[9px] flex gap-1.5 overflow-x-auto px-4 py-[5px] [scrollbar-width:none] md:-mx-[5px] md:px-[5px]"
  >
    <NuxtLink
      v-for="item in props.items"
      :key="item.label"
      :to="item.to"
      class="flex h-11 shrink-0 items-center rounded-control px-[13px] font-semibold whitespace-nowrap md:px-4"
      :class="item.active ? 'bg-sun text-on-sun' : 'hover:bg-surface-2'"
      :aria-current="item.active ? 'page' : undefined"
    >
      {{ item.label }}
    </NuxtLink>
  </nav>
</template>
