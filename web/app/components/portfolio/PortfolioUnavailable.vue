<script setup lang="ts">
import { assetName } from '~/utils/asset-name'
import { assetPath } from '~/utils/assets'

/** A carteira ainda não existe no servidor (503): o que dá para fazer enquanto isso. */
const api = useApi()
const traded = useApiData('home:most-traded', () => api.get('/api/v1/assets/lists', { params: { query: { market: 'b3', list: 'most_traded', limit: 5 } } }))
</script>

<template>
  <div class="grid gap-7 md:gap-9">
    <section class="ic-block p-5 md:p-7">
      <h2 class="ic-h1">
        Sua carteira ainda não está disponível
      </h2>
      <p class="mt-2.5 mb-5 max-w-[60ch] text-toned">
        Estamos preparando esta parte. Enquanto isso, veja os ativos da B3 e de cripto.
      </p>
      <UButton
        to="/descobrir"
        icon="i-ph-compass-bold"
        label="Olhar o mercado"
      />
    </section>
    <!-- Só aparece se a lista existir: aqui, mais um aviso de falha não ajuda. -->
    <section
      v-if="traded.data.value?.items.length"
      class="max-w-[720px]"
    >
      <h2 class="ic-h2 mb-3">
        Mais negociados na B3
      </h2>
      <div>
        <AssetRow
          v-for="asset in traded.data.value.items"
          :key="asset.symbol"
          :symbol="asset.symbol"
          :name="assetName(asset.symbol, asset.name) ?? asset.symbol"
          :asset-class="asset.asset_class"
          :to="assetPath('b3', asset.symbol)"
        >
          <MoneyValue :value="asset.close" />
          <ChangeValue :value="asset.change_pct" />
        </AssetRow>
      </div>
      <DataDate
        class="mt-2.5"
        :trade-date="traded.data.value.items[0]?.trade_date"
      />
    </section>
  </div>
</template>
