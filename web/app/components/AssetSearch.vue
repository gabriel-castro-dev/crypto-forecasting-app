<script setup lang="ts">
import type { Asset } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { CLASS_LOOK } from '~/utils/asset-class'
import { assetPath } from '~/utils/assets'

/** Busca global: ↓ ↑ andam, Enter abre, Esc fecha e mantém o texto (Design.md, seção 3). */
const props = withDefaults(defineProps<{
  autofocus?: boolean
  placeholder?: string
}>(), { autofocus: false, placeholder: 'Buscar ação, FII, ETF…' })

const emit = defineEmits<{ select: [asset: Asset] }>()

const term = ref('')
const open = ref(false)
const { results, status, query } = useAssetSearch(term)

const items = computed(() => results.value.map(asset => ({
  id: `${asset.market}:${asset.symbol}`,
  label: assetLabel(asset).code,
  description: assetLabel(asset).name,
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
</script>

<template>
  <UInputMenu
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
    icon="i-ph-magnifying-glass-bold"
    :trailing-icon="undefined"
    :loading="status === 'pending'"
    aria-label="Buscar ativo"
    @update:model-value="choose($event as Item | undefined)"
  >
    <template #trailing>
      <span />
    </template>
    <template #item-label="{ item }">
      <span
        class="font-semibold"
        translate="no"
      >{{ (item as Item).label }}</span>
    </template>
    <template #item-trailing="{ item }">
      <ClassTag
        :asset-class="(item as Item).asset.asset_class"
        :code="CLASS_LOOK[(item as Item).asset.asset_class].label"
      />
    </template>
    <template #empty>
      {{ emptyText }}
    </template>
  </UInputMenu>
</template>
