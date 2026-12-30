<script setup lang="ts">
import { refDebounced } from '@vueuse/core'
import type { FundOption } from '~/types/portfolio'
import { formatCnpj, fundTitle } from '~/utils/funds'
import type { PickedFund } from '~/utils/off-exchange-form'

/** Busca de fundo por nome ou CNPJ, no cadastro da CVM. */
const props = defineProps<{ disabled?: boolean }>()
const model = defineModel<PickedFund | null>({ required: true })

const api = useApi()
const MIN = 3
const term = ref('')
const query = refDebounced(computed(() => term.value.trim()), 300)
const { data, status } = useAsyncData<FundOption[]>(() => `funds:${query.value.toLowerCase()}`, async () => {
  if (query.value.length < MIN) return []
  return api.get('/api/v1/funds', { params: { query: { search: query.value.slice(0, 160) } } })
}, { default: () => [], immediate: false, watch: [query] })

const toItem = (fund: PickedFund) => ({ label: fundTitle(fund.name), cnpj: fund.cnpj, fund })
type Item = ReturnType<typeof toItem>
const items = computed(() => (data.value ?? []).map(toItem))
const selected = computed(() => (model.value ? toItem(model.value) : undefined))
const emptyText = computed(() => {
  if (query.value.length < MIN) return 'Digite o nome ou o CNPJ.'
  if (status.value === 'error') return 'A busca não respondeu. Tente de novo.'
  if (status.value === 'success') return 'Nenhum fundo encontrado. Tente pelo CNPJ, que está no extrato.'
  return 'Buscando…'
})
</script>

<template>
  <UInputMenu
    v-model:search-term="term"
    :model-value="selected"
    by="cnpj"
    :items="items"
    ignore-filter
    open-on-focus
    placeholder="Nome ou CNPJ do fundo"
    :disabled="props.disabled"
    :loading="status === 'pending'"
    class="w-full"
    @update:model-value="model = ($event as Item | undefined)?.fund ?? null"
  >
    <template #item-label="{ item }">
      <span class="block font-semibold wrap-anywhere whitespace-normal">{{ (item as Item).label }}</span>
      <span class="block text-sm text-toned">CNPJ {{ formatCnpj((item as Item).cnpj) }}</span>
    </template>
    <template #empty>
      {{ emptyText }}
    </template>
  </UInputMenu>
</template>
