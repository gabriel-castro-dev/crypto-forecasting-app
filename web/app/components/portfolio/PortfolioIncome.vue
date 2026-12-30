<script setup lang="ts">
import type { PortfolioIncome } from '~/types/portfolio'
import { incomeYear, splitUpcoming, taxNote } from '~/utils/portfolio'
import { monthName } from '~/utils/next-step'

/** Aba Proventos: o que vem pela frente e o que já entrou. */
const income = usePortfolioIncome()
const { hidden } = useHiddenValues()
const asTable = ref(false)

const later = (data: PortfolioIncome) => splitUpcoming(data.upcoming, data.upcoming_30d_until).later
const received = (data: PortfolioIncome) => {
  const year = incomeYear(data.received_by_month, new Date().getFullYear())
  return { ...year, note: taxNote(data.received.filter(row => row.payment_date?.startsWith(String(year.year)))) }
}
</script>

<template>
  <DataState
    :source="income"
    loading-label="Carregando seus proventos…"
    error-title="Não conseguimos carregar seus proventos"
    unavailable-title="Proventos ainda não estão disponíveis"
  >
    <template #default="{ data }">
      <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-7 md:gap-10 wide:grid-cols-2">
        <div class="grid gap-7">
          <div>
            <PortfolioUpcoming :income="data" />
            <p
              v-if="data.upcoming.length"
              class="ic-meta mt-2.5"
            >
              Valores anunciados. Podem mudar até o pagamento.
            </p>
          </div>
          <section v-if="later(data).length">
            <h2 class="ic-h2 mb-3">
              Mais adiante
            </h2>
            <ul class="ic-panel">
              <PortfolioIncomeRow
                v-for="(row, i) in later(data)"
                :key="i"
                :row="row"
              />
            </ul>
          </section>
        </div>

        <section
          v-for="year in [received(data)]"
          :key="year.year"
        >
          <h2 class="ic-h2 mb-3">
            Recebidos em {{ year.year }}: <MoneyValue
              :value="year.total"
              personal
              :decimals="2"
            />
          </h2>
          <div class="ic-panel p-4 md:p-5">
            <p
              v-if="!year.total"
              class="text-toned"
            >
              Nenhum provento recebido. Eles aparecem aqui quando você importa o arquivo de Movimentação da B3.
            </p>
            <p
              v-else-if="hidden"
              class="text-toned"
            >
              Gráfico oculto porque mostra valores em reais.
            </p>
            <template v-else>
              <table
                v-if="asTable"
                class="w-full text-[0.9375rem]"
              >
                <thead class="text-[0.8125rem] text-toned">
                  <tr class="*:pb-2 *:font-medium">
                    <th
                      scope="col"
                      class="text-left"
                    >
                      Mês
                    </th>
                    <th
                      scope="col"
                      class="text-right"
                    >
                      Recebido
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="(amount, i) in year.months"
                    :key="i"
                    class="border-t border-line *:py-2"
                  >
                    <th
                      scope="row"
                      class="text-left font-normal"
                    >
                      {{ monthName(`${year.year}-${String(i + 1).padStart(2, '0')}`, new Date(`${year.year}-06-15`)) }}
                    </th>
                    <td class="text-right">
                      <MoneyValue
                        :value="amount"
                        personal
                        :decimals="2"
                      />
                    </td>
                  </tr>
                </tbody>
              </table>
              <PortfolioReceivedChart
                v-else
                :months="year.months"
                :label="`Proventos recebidos por mês em ${year.year}, em reais. Use as setas para ver cada mês.`"
              />
              <UButton
                variant="ghost"
                class="mt-2 -ml-2.5"
                :label="asTable ? 'Ver como gráfico' : 'Ver como tabela'"
                @click="asTable = !asTable"
              />
            </template>
          </div>
          <p
            v-if="year.note"
            class="ic-meta mt-2.5"
          >
            {{ year.note }}
          </p>
        </section>
      </div>
    </template>
  </DataState>
</template>
