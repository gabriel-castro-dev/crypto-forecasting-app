<script setup lang="ts">
import type { Income, PortfolioIncome } from '~/types/portfolio'
import type { Holding } from '~/utils/holdings'
import type { WealthClass } from '~/utils/asset-class'
import { assetPath } from '~/utils/assets'
import { dayOf, farYear, formatDay } from '~/utils/br-format'
import { incomeAmounts, INCOME_LABEL, incomeYear, splitUpcoming, taxNote } from '~/utils/portfolio'

/** Aba Proventos: o que vem pela frente e o que já entrou. */
const props = defineProps<{ rows: readonly Holding[] }>()
const income = usePortfolioIncome()

const START = 3
const all = ref(false)

/** A API não diz a classe: vale a do papel na carteira; quem já saiu dela, pelo tipo do provento. */
function classOf(row: Income): WealthClass | null {
  // Quatro letras e um número só: ação. FII, ETF, unit e BDR têm dois.
  return props.rows.find(item => item.key === row.symbol)?.assetClass
    ?? ({ fii_income: 'fii', jcp: 'stock' } as Record<string, WealthClass>)[row.kind]
    ?? (/^[A-Z0-9]{4}[3-8]$/.test(row.symbol) ? 'stock' : null)
}
const view = (data: PortfolioIncome) => {
  const { soon, later } = splitUpcoming(data.upcoming, data.upcoming_30d_until)
  const year = incomeYear(data.received_by_month, new Date().getFullYear())
  return { soon, later, year, yearNote: taxNote(data.received.filter(row => row.payment_date?.startsWith(String(year.year)))) }
}
/** Passado o dia, o direito já é da pessoa, mesmo que ela tenha vendido depois. */
function recordText(row: Income): string {
  if (!row.record_date) return ''
  return row.record_date < dayOf(new Date()) ? `. Seu, porque você tinha em ${formatDay(row.record_date)}` : `. Ter até ${formatDay(row.record_date)}`
}
/** Até 30 dias à frente, o ano só atrapalha. */
const dayMonth = (day: string) => `${day.slice(8, 10)}/${day.slice(5, 7)}`
const HELP = {
  jcp: 'Juros sobre capital próprio: outra forma de a empresa dividir o lucro. Já sem o imposto.',
  until: 'Quem tem o ativo no fim deste dia recebe o provento.',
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
      <div
        v-for="{ soon, later, year, yearNote } in [view(data)]"
        :key="year.year"
        class="grid grid-cols-[minmax(0,1fr)] items-start gap-9 wide:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)] wide:gap-16"
      >
        <div class="grid gap-8">
          <section>
            <h2 class="ic-h2">
              Você vai receber
              <HelpTip
                v-if="soon.length"
                term="ter até"
                :text="HELP.until"
              />
            </h2>
            <template v-if="soon.length">
              <p class="mt-1.5 mb-2 text-toned">
                <MoneyValue
                  class="mr-1 text-[1.625rem] font-bold text-default"
                  :value="data.upcoming_30d.amount"
                  personal
                  :decimals="2"
                />
                até {{ dayMonth(data.upcoming_30d_until) }}. {{ taxNote(soon) }}
              </p>
              <ul>
                <TileRow
                  v-for="(row, i) in soon"
                  :key="i"
                  :title="row.symbol"
                  :asset-class="classOf(row)"
                  :date="row.payment_date"
                  :to="assetPath('b3', row.symbol)"
                >
                  <template #title>
                    <span translate="no">{{ row.symbol }}</span>
                  </template>
                  {{ INCOME_LABEL[row.kind] }}{{ recordText(row) }}
                  <template #end>
                    <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
                      <MoneyValue
                        :value="incomeAmounts(row).main"
                        personal
                        :decimals="2"
                      />
                      <span
                        v-if="incomeAmounts(row).unknownTax"
                        class="block text-sm font-normal text-toned"
                      >antes do imposto</span>
                      <span
                        v-else-if="incomeAmounts(row).beforeTax !== null"
                        class="block text-sm font-normal text-toned"
                      ><MoneyValue
                        :value="incomeAmounts(row).beforeTax"
                        personal
                        :decimals="2"
                      /> antes do imposto</span>
                    </div>
                  </template>
                </TileRow>
              </ul>
            </template>
            <p
              v-else
              class="mt-1.5 max-w-[60ch] text-toned"
            >
              {{ data.has_announcements
                ? `Nenhum pagamento anunciado para você até ${formatDay(data.upcoming_30d_until)}.`
                : 'Os proventos anunciados ainda não estão disponíveis. Por enquanto, mostramos só o que você já recebeu, pelo arquivo da B3.' }}
            </p>
          </section>

          <section v-if="later.length">
            <h2 class="ic-h2-2 mb-1.5">
              Mais adiante
            </h2>
            <ul>
              <TileRow
                v-for="(row, i) in later"
                :key="i"
                :title="row.symbol"
                :asset-class="classOf(row)"
                :date="row.payment_date"
                code="Sem data"
                :to="assetPath('b3', row.symbol)"
              >
                <template #title>
                  <span translate="no">{{ row.symbol }}</span>
                </template>
                {{ [INCOME_LABEL[row.kind], farYear(row.payment_date)].filter(Boolean).join(' ') }}{{ recordText(row) }}
                <template #end>
                  <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
                    <MoneyValue
                      :value="incomeAmounts(row).main"
                      personal
                      :decimals="2"
                    />
                    <span
                      v-if="incomeAmounts(row).unknownTax"
                      class="block text-sm font-normal text-toned"
                    >antes do imposto</span>
                  </div>
                </template>
              </TileRow>
            </ul>
          </section>
          <p
            v-if="data.upcoming.length"
            class="ic-meta -mt-4"
          >
            Valores anunciados. Podem mudar até o pagamento.
            <template v-if="data.upcoming.some(row => row.kind === 'jcp')">
              JCP <HelpTip
                term="JCP"
                :text="HELP.jcp"
              />
            </template>
          </p>
        </div>

        <section>
          <h2 class="ic-h2 mb-3">
            <template v-if="year.total">
              Você recebeu <MoneyValue
                :value="year.total"
                personal
                :decimals="0"
              /> em {{ year.year }}
            </template>
            <template v-else>
              Nada recebido em {{ year.year }}
            </template>
          </h2>
          <p
            v-if="!year.total"
            class="max-w-[60ch] text-toned"
          >
            Os proventos pagos aparecem aqui quando você envia o arquivo de Movimentação da B3.
          </p>
          <template v-else>
            <HoldingsReceivedChart
              :year="year.year"
              :months="year.months"
            />
            <p
              v-if="yearNote"
              class="ic-meta mt-3"
            >
              {{ yearNote }}
            </p>
          </template>
          <template v-if="data.received.length">
            <h3 class="ic-h3 mt-6 mb-1">
              Últimos pagamentos
            </h3>
            <ul>
              <TileRow
                v-for="(row, i) in all ? data.received : data.received.slice(0, START)"
                :key="i"
                :title="row.symbol"
                :asset-class="classOf(row)"
                :date="row.payment_date"
                code="Sem data"
                :to="assetPath('b3', row.symbol)"
              >
                <template #title>
                  <span translate="no">{{ row.symbol }}</span>
                </template>
                {{ INCOME_LABEL[row.kind] }}. Pago{{ row.payment_date && !row.payment_date.startsWith(String(new Date().getFullYear())) ? ` em ${formatDay(row.payment_date)}` : '' }}
                <template #end>
                  <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
                    <MoneyValue
                      :value="incomeAmounts(row).main"
                      personal
                      :decimals="2"
                    />
                  </div>
                </template>
              </TileRow>
            </ul>
            <UButton
              v-if="data.received.length > START"
              variant="ghost"
              class="mt-1 -ml-2.5"
              :aria-expanded="all"
              :label="all ? 'Mostrar menos' : 'Ver todos'"
              @click="all = !all"
            />
          </template>
        </section>
      </div>
    </template>
  </DataState>
</template>
