<script setup lang="ts">
import { onKeyStroke, useMediaQuery } from '@vueuse/core'
import type { WealthClass } from '~/utils/asset-class'

/**
 * Ficha de um papel. Acima de 1360 px, coluna ao lado da lista (quem usa reserva 330 px na grade);
 * de 768 a 1360, por cima dela; no celular, folha. Esc fecha e o foco volta para a linha.
 */
const props = withDefaults(defineProps<{
  title: string
  assetClass?: WealthClass | null
}>(), { assetClass: null })

const open = defineModel<boolean>('open', { required: true })

const slots = defineSlots<{
  /** O número grande, na cor da classe. */
  value?: () => unknown
  /** De quando é o valor. */
  note?: () => unknown
  default?: () => unknown
  actions?: () => unknown
}>()

const slotNames = computed(() => Object.keys(slots) as (keyof typeof slots)[])

const isMobile = useMediaQuery('(max-width: 767px)')
const panel = useTemplateRef<HTMLElement>('panel')
let opener: HTMLElement | null = null

watch(open, async (isOpen) => {
  if (isMobile.value) return // a folha cuida do foco
  if (isOpen) {
    opener = document.activeElement as HTMLElement | null
    await nextTick()
    panel.value?.focus({ preventScroll: true })
  } else {
    opener?.focus({ preventScroll: true })
    opener = null
  }
}, { immediate: true, flush: 'sync' })

// Trocou de papel com a ficha aberta: o leitor de tela anuncia a nova.
watch(() => props.title, async () => {
  if (!open.value || isMobile.value) return
  opener = document.activeElement as HTMLElement | null
  await nextTick()
  panel.value?.focus({ preventScroll: true })
})

onKeyStroke('Escape', (event) => {
  if (!open.value || isMobile.value || event.defaultPrevented) return
  if ((event.target as HTMLElement).closest('[role="dialog"], [role="menu"]')) return
  open.value = false
})
</script>

<template>
  <UDrawer
    v-if="isMobile"
    v-model:open="open"
    :title="props.title"
    :handle="false"
    :ui="{ container: 'gap-0 overflow-y-auto p-0 max-h-[90dvh]', header: 'sr-only', body: 'ic-block rounded-b-none pb-[env(safe-area-inset-bottom)]', content: 'overflow-hidden' }"
  >
    <template #body>
      <DetailPanelContent
        :title="props.title"
        :asset-class="props.assetClass"
        @close="open = false"
      >
        <template
          v-for="name in slotNames"
          #[name]
        >
          <slot :name="name" />
        </template>
      </DetailPanelContent>
    </template>
  </UDrawer>
  <aside
    v-else-if="open"
    ref="panel"
    tabindex="-1"
    :aria-label="props.title"
    class="ic-block sticky top-5 max-h-[calc(100dvh-2.5rem)] overflow-y-auto outline-none max-desk:fixed max-desk:right-5 max-desk:z-20 max-desk:w-[21.25rem] max-desk:[box-shadow:var(--ic-shadow)]"
  >
    <DetailPanelContent
      :title="props.title"
      :asset-class="props.assetClass"
      @close="open = false"
    >
      <template
        v-for="name in slotNames"
        #[name]
      >
        <slot :name="name" />
      </template>
    </DetailPanelContent>
  </aside>
</template>
