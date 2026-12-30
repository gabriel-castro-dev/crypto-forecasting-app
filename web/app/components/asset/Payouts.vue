<script setup lang="ts">
import type { AssetClass } from '~/types/api'
import { JCP_HELP, RECORD_DATE_HELP, payoutView, payoutsSummary } from '~/utils/payouts'

/** Proventos anunciados e pagos do ativo, do mais novo para o mais antigo. Em 503, não aparece. */
const props = defineProps<{ symbol: string, assetClass: AssetClass }>()

const FIRST = 6

const api = useApi()
const payouts = useApiData(
  () => `asset-events:${props.symbol}`,
  () => api.get('/api/v1/assets/{market}/{symbol}/events', { params: { path: { market: 'b3', symbol: props.symbol } } }),
)
const all = computed(() => (payouts.data.value?.events ?? []).map(event => payoutView(event)))
const showAll = ref(false)
const rows = computed(() => (showAll.value ? all.value : all.value.slice(0, FIRST)))
const firstJcp = computed(() => rows.value.findIndex(row => row.isJcp))
</script>

<template>
  <section v-if="payouts.phase.value !== 'missing' && payouts.phase.value !== 'unavailable'">
    <h2 class="ic-h2">
      Proventos
    </h2>
    <DataState
      :source="payouts"
      loading-label="Carregando os proventos…"
      error-title="Não conseguimos carregar os proventos"
      unavailable-title="Os proventos ainda não estão disponíveis"
    >
      <template #default="{ data }">
        <p>
          {{ payoutsSummary(data, props.assetClass) }}
        </p>
        <template v-if="rows.length">
          <ul class="mt-1.5">
            <TileRow
              v-for="(row, i) in rows"
              :key="i"
              :asset-class="props.assetClass"
              :date="row.date"
              code="Sem data"
              :title="row.kind"
            >
              <template #title>
                {{ row.kind }}
                <!-- Uma ajuda por termo basta. -->
                <HelpTip
                  v-if="i === firstJcp"
                  term="JCP"
                  :text="JCP_HELP"
                />
              </template>
              {{ row.text }}
              <HelpTip
                v-if="i === 0"
                term="ter até"
                :text="RECORD_DATE_HELP"
              />
              <template #end>
                <span class="num block text-[1.0625rem] font-bold">{{ row.amount }}</span>
                <span
                  v-if="row.beforeTax"
                  class="block max-w-[17ch] text-sm text-toned md:max-w-none"
                >{{ row.beforeTax }}</span>
              </template>
            </TileRow>
          </ul>
          <UButton
            v-if="all.length > FIRST"
            class="mt-2 -ml-2.5"
            variant="ghost"
            :label="showAll ? 'Mostrar menos' : 'Mostrar mais proventos'"
            :aria-expanded="showAll"
            @click="showAll = !showAll"
          />
        </template>
      </template>
    </DataState>
  </section>
</template>
