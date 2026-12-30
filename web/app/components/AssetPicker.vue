<script setup lang="ts">
import { assetLabel } from '~/utils/asset-label'
import { CLASS_LOOK } from '~/utils/asset-class'
import type { PickedAsset } from '~/utils/assets'

/** Campo "Escolher ativo", por nome ou código. Só B3, porque a Carteira ainda não reúne cripto; `any-market` inclui cripto. */
const props = withDefaults(defineProps<{ placeholder?: string, disabled?: boolean, label?: string, anyMarket?: boolean }>(), {
  placeholder: 'Nome ou código, como PETR4',
  disabled: false,
  label: undefined,
  anyMarket: false,
})
const model = defineModel<PickedAsset | null>({ required: true })

const term = ref('')
const { results, status, query } = useAssetSearch(term, 8, props.anyMarket ? undefined : 'b3')

function toItem(asset: PickedAsset) {
  const { code, name } = assetLabel({ ...asset, market: asset.market ?? 'b3' })
  return { label: name ? `${code}, ${name}` : code, symbol: asset.symbol, code, name, kind: CLASS_LOOK[asset.asset_class].label, asset }
}
type Item = ReturnType<typeof toItem>
const items = computed(() => results.value.map(toItem))
const selected = computed(() => (model.value ? toItem(model.value) : undefined))

const emptyText = computed(() => {
  if (!query.value) return 'Digite o nome ou o código.'
  if (status.value === 'error') return 'A busca não respondeu. Tente de novo.'
  if (status.value === 'success') return `Nada encontrado para “${query.value}”. Busque pelo código, como PETR4.`
  return 'Buscando…'
})
</script>

<template>
  <UInputMenu
    v-model:search-term="term"
    :model-value="selected"
    by="symbol"
    :items="items"
    ignore-filter
    open-on-focus
    :placeholder="props.placeholder"
    :disabled="props.disabled"
    :loading="status === 'pending'"
    :aria-label="props.label"
    autocapitalize="characters"
    class="w-full"
    @update:model-value="model = ($event as Item | undefined)?.asset ?? null"
  >
    <template #item-label="{ item }">
      <span
        class="font-semibold"
        translate="no"
      >{{ (item as Item).code }}</span>
      <span class="ml-2 text-toned">{{ (item as Item).name }}</span>
    </template>
    <template #item-trailing="{ item }">
      <ClassTag
        :asset-class="(item as Item).asset.asset_class"
        :code="(item as Item).kind"
      />
    </template>
    <template #empty>
      {{ emptyText }}
    </template>
  </UInputMenu>
</template>
