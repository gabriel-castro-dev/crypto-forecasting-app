<script setup lang="ts">
/**
 * Lançar à mão: bolsa, renda fixa ou fundo (`?tipo=`). Da ficha chegam o código do papel
 * (`?papel=`) ou a chave do fundo (`?fundo=`), nunca valores.
 */
const TYPES = [
  { value: 'bolsa', label: 'Bolsa' },
  { value: 'renda-fixa', label: 'Renda fixa' },
  { value: 'fundo', label: 'Fundo' },
] as const
type EntryType = typeof TYPES[number]['value']

const route = useRoute()
const type = computed<EntryType>({
  get: () => TYPES.find(item => item.value === route.query.tipo)?.value ?? 'bolsa',
  set: value => void navigateTo({ path: '/carteira/lancar', query: value === 'bolsa' ? {} : { tipo: value } }, { replace: true }),
})

const wanted = computed(() => ({ paper: type.value === 'renda-fixa' && route.query.papel, fund: type.value === 'fundo' && route.query.fundo }))
const fixedIncome = usePortfolioFixedIncome()
const funds = usePortfolioFunds()
const paper = computed(() => fixedIncome.data.value?.papers.find(item => item.code === wanted.value.paper) ?? null)
const fund = computed(() => funds.data.value?.funds.find(item => item.key === wanted.value.fund) ?? null)

const editing = ref(false)
const title = computed(() => {
  if (editing.value) return 'Corrigir lançamento'
  return { 'bolsa': 'Lançar compra ou venda', 'renda-fixa': 'Lançar renda fixa', 'fundo': 'Lançar fundo' }[type.value]
})
useHead({ title })
</script>

<template>
  <div>
    <ScreenHeader
      :title="title"
      :back="{ label: 'Carteira', to: '/carteira' }"
    />
    <div class="grid max-w-[35rem] big:max-w-[44rem] grid-cols-[minmax(0,1fr)] gap-7">
      <SegmentedControl
        v-if="!editing && !wanted.paper && !wanted.fund"
        v-model="type"
        :options="TYPES"
        label="Tipo de investimento"
        block
      />
      <EntryExchange
        v-if="type === 'bolsa'"
        @editing="editing = $event"
      />
      <DataState
        v-else-if="wanted.paper"
        :source="fixedIncome"
        loading-label="Carregando o papel…"
        error-title="Não conseguimos carregar este papel"
        unavailable-title="Renda fixa ainda não está disponível"
      >
        <EntryPaperMovement
          v-if="paper"
          :paper="paper"
        />
        <EmptyState
          v-else
          title="Este papel não está na sua carteira"
          :actions="[{ label: 'Lançar outro papel', to: '/carteira/lancar?tipo=renda-fixa' }]"
        />
      </DataState>
      <EntryPaper v-else-if="type === 'renda-fixa'" />
      <DataState
        v-else-if="wanted.fund"
        :source="funds"
        loading-label="Carregando o fundo…"
        error-title="Não conseguimos carregar este fundo"
        unavailable-title="Fundos ainda não estão disponíveis"
      >
        <EntryFund
          v-if="fund"
          :fund="fund"
        />
        <EmptyState
          v-else
          title="Este fundo não está na sua carteira"
          :actions="[{ label: 'Lançar outro fundo', to: '/carteira/lancar?tipo=fundo' }]"
        />
      </DataState>
      <EntryFund v-else />
    </div>
  </div>
</template>
