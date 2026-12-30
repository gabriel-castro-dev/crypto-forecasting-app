<script setup lang="ts">
import type { AssetClass } from '~/types/api'
import { assetUnit } from '~/utils/asset-label'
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
</script>

<template>
  <section v-if="payouts.phase.value !== 'missing' && payouts.phase.value !== 'unavailable'">
    <h2 class="ic-h2 mb-3">
      Proventos
    </h2>
    <DataState
      :source="payouts"
      loading-label="Carregando os proventos…"
      error-title="Não conseguimos carregar os proventos"
      unavailable-title="Os proventos ainda não estão disponíveis"
    >
      <template #default="{ data }">
        <p class="text-toned">
          {{ payoutsSummary(data, props.assetClass) }}
        </p>
        <template v-if="rows.length">
          <div class="ic-panel mt-3 hidden md:block">
            <table class="ic-table">
              <thead>
                <tr>
                  <th data-left>
                    Tipo
                  </th>
                  <th>Por {{ assetUnit(props.assetClass) }}</th>
                  <th>
                    Para receber, ter até
                    <HelpTip
                      term="para receber, ter até"
                      :text="RECORD_DATE_HELP"
                    />
                  </th>
                  <th>Pagamento</th>
                  <th data-left>
                    Situação
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(row, i) in rows"
                  :key="i"
                >
                  <td data-left>
                    {{ row.kind }}
                    <HelpTip
                      v-if="row.isJcp"
                      term="JCP"
                      :text="JCP_HELP"
                    />
                  </td>
                  <td>
                    {{ row.amount }}
                    <span
                      v-if="row.beforeTax"
                      class="block text-[0.8125rem] text-toned"
                    >{{ row.beforeTax }}</span>
                  </td>
                  <td>{{ row.recordDate }}</td>
                  <td>{{ row.paymentDate }}</td>
                  <td data-left>
                    {{ row.status }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <ul class="ic-panel mt-3 md:hidden">
            <li
              v-for="(row, i) in rows"
              :key="i"
              class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-t border-line px-4 py-3 first:border-t-0"
            >
              <span>
                <span class="block font-[550]">
                  {{ row.kind }}
                  <HelpTip
                    v-if="row.isJcp"
                    term="JCP"
                    :text="JCP_HELP"
                  />
                </span>
                <span class="block text-sm text-toned">{{ row.payment }}</span>
                <span class="block text-sm text-toned">{{ row.entitlement }}</span>
              </span>
              <span class="num text-right">
                {{ row.amount }}
                <span
                  v-if="row.beforeTax"
                  class="block text-[0.8125rem] text-toned"
                >{{ row.beforeTax }}</span>
              </span>
            </li>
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
