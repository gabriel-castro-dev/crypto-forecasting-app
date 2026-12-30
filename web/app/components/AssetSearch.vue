<script setup lang="ts">
import { onKeyStroke } from '@vueuse/core'
import type { Asset } from '~/types/api'
import { ASSET_CLASS_LABEL, assetPath } from '~/utils/assets'

/** Busca global: ↓ ↑ andam, Enter abre, Esc fecha e mantém o texto (Design.md, seção 12). */
const props = withDefaults(defineProps<{
  /** Foca com a tecla `/`. Só uma busca por tela deve ligar isto. */
  shortcut?: boolean
  autofocus?: boolean
  placeholder?: string
}>(), { shortcut: false, autofocus: false, placeholder: 'Buscar ação, FII, ETF…' })

const emit = defineEmits<{ select: [asset: Asset] }>()

const term = ref('')
const open = ref(false)
const { results, status, query } = useAssetSearch(term)
const menu = useTemplateRef('menu')

const items = computed(() => results.value.map(asset => ({
  id: `${asset.market}:${asset.symbol}`,
  label: asset.symbol,
  description: asset.name,
  kind: ASSET_CLASS_LABEL[asset.asset_class],
  asset,
})))
type Item = (typeof items.value)[number]

const emptyText = computed(() => {
  if (!query.value) return 'Digite o nome ou o código, como PETR4.'
  if (status.value === 'error') return 'A busca não respondeu. Tente de novo.'
  if (status.value === 'success') return `Nada encontrado para “${query.value}”. Busque pelo código, como PETR4.`
  return 'Buscando…'
})

async function choose(item: Item | undefined) {
  if (!item) return
  term.value = ''
  open.value = false
  emit('select', item.asset)
  await navigateTo(assetPath(item.asset.market, item.asset.symbol))
}

onKeyStroke('/', (event) => {
  if (!props.shortcut || event.ctrlKey || event.metaKey || event.altKey) return
  const target = event.target as HTMLElement
  if (target.isContentEditable || target.closest('input, textarea, select, [role="dialog"]')) return
  event.preventDefault()
  menu.value?.inputRef?.focus()
})
</script>

<template>
  <UInputMenu
    ref="menu"
    v-model:search-term="term"
    v-model:open="open"
    :model-value="undefined"
    :items="items"
    ignore-filter
    :reset-search-term-on-blur="false"
    :reset-search-term-on-select="false"
    open-on-focus
    :autofocus="props.autofocus"
    :placeholder="props.placeholder"
    icon="i-lucide-search"
    :trailing-icon="undefined"
    :loading="status === 'pending'"
    aria-label="Buscar ativo"
    :ui="{ base: 'min-h-11 text-[0.9375rem]' }"
    @update:model-value="choose($event as Item | undefined)"
  >
    <template #trailing>
      <kbd
        v-if="props.shortcut && !term"
        class="pointer-events-none rounded-[6px] border border-line px-[7px] font-sans text-xs text-dimmed"
        aria-hidden="true"
      >/</kbd>
      <span v-else />
    </template>
    <template #item-label="{ item }">
      <span
        class="font-semibold"
        translate="no"
      >{{ (item as Item).label }}</span>
    </template>
    <template #item-trailing="{ item }">
      <span class="text-[0.8125rem] text-dimmed">{{ (item as Item).kind }}</span>
    </template>
    <template #empty>
      {{ emptyText }}
    </template>
  </UInputMenu>
</template>
