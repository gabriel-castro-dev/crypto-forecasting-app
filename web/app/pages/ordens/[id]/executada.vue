<script setup lang="ts">
/** "Já executei": quantidade, preço e data da nota. Só ordem preparada chega aqui. */
useHead({ title: 'Como a ordem foi executada?' })
const id = String((useRoute().params as { id: string }).id)
const api = useApi()
const source = useApiData(`order:${id}`, () => api.get('/api/v1/orders/{order_id}', { params: { path: { order_id: id } } }))
</script>

<template>
  <div>
    <ScreenHeader
      title="Como a ordem foi executada?"
      :back="{ label: 'Ordem', to: `/ordens/${id}` }"
    />
    <DataState
      :source="source"
      loading-label="Carregando a ordem…"
      error-title="Não conseguimos carregar esta ordem"
      unavailable-title="Ordens ainda não estão disponíveis"
    >
      <template #default="{ data }">
        <OrderExecutedForm
          v-if="data.can_mark_executed"
          :order="data"
        />
        <EmptyState
          v-else
          icon="i-lucide-receipt-text"
          title="Esta ordem não espera resposta"
          description="Ela já foi resolvida, ou é uma simulação."
          :actions="[{ label: 'Ver a ordem', to: `/ordens/${id}` }]"
        />
      </template>
      <template #missing>
        <EmptyState
          title="Não encontramos esta ordem"
          icon="i-lucide-receipt-text"
          :actions="[{ label: 'Ver minhas ordens', to: '/ordens' }]"
        />
      </template>
    </DataState>
  </div>
</template>
