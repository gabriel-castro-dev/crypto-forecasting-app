<script setup lang="ts">
import type { Asset, AssetClass, Market } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { assetPath } from '~/utils/assets'

/** Descobrir sem as listas do mercado (503): a busca funciona, e alguns ativos servem de exemplo. */
const props = defineProps<{ market: Market, assetClass?: AssetClass }>()

const api = useApi()
const assets = useApiData<Asset[]>(
  () => `some-assets:${props.market}:${props.assetClass ?? ''}`,
  () => api.get('/api/v1/assets', { params: { query: { market: props.market, class: props.assetClass, limit: 10 } } }),
)
</script>

<template>
  <section class="grid grid-cols-[minmax(0,1fr)] gap-4">
    <div role="status">
      <h2 class="ic-h2">
        As listas ainda não estão prontas
      </h2>
      <p class="mt-1 text-toned">
        Busque pelo nome ou código{{ assets.data.value?.length ? ', ou abra um destes ativos' : '' }}.
      </p>
    </div>
    <!-- Só aparece se houver ativos: aqui, mais um aviso de falha não ajuda. -->
    <div
      v-if="assets.data.value?.length"
      class="border-b border-line"
    >
      <AssetRow
        v-for="asset in assets.data.value"
        :key="asset.symbol"
        :symbol="assetLabel(asset).code"
        :name="assetLabel(asset).name || asset.symbol"
        :asset-class="asset.asset_class"
        :to="assetPath(asset.market, asset.symbol)"
      />
    </div>
  </section>
</template>
