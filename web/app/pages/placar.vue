<script setup lang="ts">
import { assetBackTarget } from '~/utils/nav'
import { termLabel } from '~/utils/price-range'
import { endedText, hitsPer100, scoreBasis, scoreHeadline } from '~/utils/scorecard'
import { formatNumber } from '~/utils/format'

/** Placar: dá para confiar na faixa? Conta todas as que já terminaram na B3. */
useHead({ title: 'Placar da previsão' })

const back = assetBackTarget(window.history.state?.back)
const scorecard = useScorecard()
</script>

<template>
  <div>
    <ScreenHeader
      title="Placar da previsão"
      :back="back"
    />

    <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
      <DataState
        :source="scorecard"
        loading-label="Carregando o placar…"
        error-title="Não conseguimos carregar o placar"
        unavailable-title="O placar ainda não está disponível"
      >
        <template #default="{ data }">
          <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
            <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-7 wide:grid-cols-[minmax(0,1fr)_25rem] wide:gap-14">
              <section>
                <h2 class="max-w-[28ch] text-2xl leading-[1.3]">
                  {{ scoreHeadline(data).title }}
                </h2>
                <p class="mt-2.5 max-w-[60ch] text-toned">
                  {{ scoreHeadline(data).text }}
                </p>
                <div
                  v-if="hitsPer100(data) !== null"
                  class="mt-5 grid max-w-[28.75rem] grid-cols-20 gap-[0.3125rem]"
                  role="img"
                  :aria-label="`${hitsPer100(data)} pontos cheios e ${100 - hitsPer100(data)!} vazios`"
                >
                  <span
                    v-for="i in 100"
                    :key="i"
                    class="aspect-square rounded-full"
                    :class="i <= hitsPer100(data)! ? 'bg-(--ic-line)' : 'border-2 border-(--ic-text-2)'"
                  />
                </div>
                <p
                  v-if="data.total"
                  class="ic-meta mt-3.5"
                >
                  {{ scoreBasis(data) }}
                </p>
              </section>

              <section v-if="data.total">
                <h2 class="ic-h2 mb-3">
                  Por prazo
                </h2>
                <div>
                  <table class="ic-table">
                    <thead>
                      <tr>
                        <th data-left>
                          Prazo
                        </th>
                        <th>Acertos</th>
                        <th>Encerradas</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr
                        v-for="row in data.horizons"
                        :key="row.horizon_sessions"
                      >
                        <td data-left>
                          {{ termLabel(row.horizon_sessions, 'b3') }}
                        </td>
                        <td>
                          <b
                            v-if="hitsPer100(row) !== null"
                            class="font-semibold"
                          >{{ hitsPer100(row) }} de 100</b>
                          <span
                            v-else
                            class="whitespace-normal text-toned"
                          >{{ row.total ? 'Ainda é pouco' : 'Nenhuma ainda' }}</span>
                        </td>
                        <td>{{ formatNumber(row.total, 0) }}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </section>
            </div>

            <section v-if="data.latest.length">
              <h2 class="ic-h2 mb-3">
                Últimas que terminaram
              </h2>
              <ul>
                <TileRow
                  v-for="row in data.latest"
                  :key="`${row.symbol}:${row.horizon_sessions}:${row.target_date}`"
                  :code="row.symbol"
                  :title="`${row.hit ? 'Dentro' : 'Fora'} da faixa`"
                >
                  {{ endedText(row) }}
                  <template #end>
                    <UIcon
                      :name="row.hit ? 'i-ph-check-bold' : 'i-ph-x-bold'"
                      class="size-5"
                      aria-hidden="true"
                    />
                  </template>
                </TileRow>
              </ul>
            </section>
          </div>
        </template>
      </DataState>

      <section class="max-w-[68ch]">
        <h2 class="ic-h2 mb-3">
          Como contamos
        </h2>
        <p class="text-toned">
          Toda faixa publicada entra na conta, inclusive as que erraram. Nada é alterado nem apagado depois.
          O preço final soma os proventos pagos no período. Por enquanto, o placar cobre só ativos da B3.
        </p>
      </section>
    </div>
  </div>
</template>
