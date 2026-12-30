<script setup lang="ts">
import { assetLabel } from '~/utils/asset-label'
import { assetPath } from '~/utils/assets'

/** Resultado da busca do Descobrir, nos dois mercados. */
const props = defineProps<{ term: string }>()
const emit = defineEmits<{ clear: [] }>()

const { results, status, query } = useAssetSearch(toRef(() => props.term), 30)
const announcement = computed(() => {
  if (status.value !== 'success') return ''
  return results.value.length === 1 ? '1 ativo encontrado' : `${results.value.length} ativos encontrados`
})
</script>

<template>
  <div :aria-busy="status === 'pending'">
    <p
      class="sr-only"
      role="status"
    >
      {{ announcement }}
    </p>
    <div
      v-if="results.length"
      class="border-b border-line"
      :class="status === 'pending' ? 'opacity-60' : ''"
    >
      <AssetRow
        v-for="asset in results"
        :key="`${asset.market}:${asset.symbol}`"
        :symbol="assetLabel(asset).code"
        :name="assetLabel(asset).name || asset.symbol"
        :asset-class="asset.asset_class"
        :to="assetPath(asset.market, asset.symbol)"
      />
    </div>
    <EmptyState
      v-else-if="status === 'success'"
      :title="`Nada encontrado para “${query}”`"
      description="Confira a grafia ou busque pelo código, como PETR4."
      :actions="[{ label: 'Limpar busca', color: 'neutral', variant: 'outline', onClick: () => emit('clear') }]"
    />
    <EmptyState
      v-else-if="status === 'error'"
      icon="i-ph-warning-bold"
      title="A busca não respondeu"
      description="Espere alguns segundos e digite de novo."
      :actions="[{ label: 'Limpar busca', color: 'neutral', variant: 'outline', onClick: () => emit('clear') }]"
    />
  </div>
</template>
