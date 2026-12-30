<script setup lang="ts">
import type { Import } from '~/composables/useImport'
import { formatDay } from '~/utils/br-format'
import { countOf, importAction, newEntries } from '~/utils/import-files'

/** "Conferir antes de salvar": perguntas e lançamentos à esquerda, o resumo à direita. */
const props = defineProps<{ work: Import }>()
const emit = defineEmits<{ save: [], back: [] }>()

const { preview, answers, fundAnswers, busy } = props.work
const postponed = ref<string[]>([])
const postponedFunds = ref<string[]>([])

const waiting = computed(() => preview.value?.unrecognized_symbols ?? [])
const asking = computed(() => waiting.value.filter(item => !postponed.value.includes(item.source_symbol)))
const left = computed(() => waiting.value.filter(item => postponed.value.includes(item.source_symbol)))
const funds = computed(() => preview.value?.funds ?? [])
const fundsToAsk = computed(() => funds.value.filter(fund => !fund.cnpj && fund.candidates?.length))
const papers = computed(() => preview.value?.fixed_income?.lines ?? [])
const similar = computed(() => preview.value?.lines.some(line => line.possible_duplicate_of) ?? false)
const action = computed(() => (preview.value ? importAction(preview.value) : 'nothing'))
const label = computed(() => ({ import: 'Salvar na carteira', later: 'Guardar para depois', check: 'Conferir quantidades', nothing: 'Ver carteira' })[action.value])
const nothingNew = computed(() => ({
  import: preview.value && !newEntries(preview.value) && preview.value.fixed_income?.reported ? 'Os lançamentos já estavam aqui. Vamos guardar os valores e vencimentos que a Posição trouxe.' : '',
  check: 'Vamos usar o arquivo de Posição para conferir se as suas quantidades batem com as da B3.',
  later: 'Guardamos o que não reconhecemos e perguntamos de novo no Início.',
  nothing: 'Tudo deste arquivo já está na sua carteira.',
})[action.value])

function answerFund(name: string, cnpj: string | null) {
  fundAnswers.value = { ...fundAnswers.value, [name]: cnpj }
}
function postponeFund(name: string) {
  postponedFunds.value.push(name)
  answerFund(name, null)
}
</script>

<template>
  <div
    v-if="preview"
    class="grid grid-cols-[minmax(0,1fr)] items-start gap-8 wide:grid-cols-[minmax(0,1fr)_23.75rem] wide:gap-14"
  >
    <div class="grid grid-cols-[minmax(0,1fr)] gap-8 md:gap-10">
      <template
        v-for="fund in fundsToAsk"
        :key="fund.fund_name"
      >
        <FundQuestion
          v-if="!postponedFunds.includes(fund.fund_name)"
          :fund-name="fund.fund_name"
          :options="fund.candidates ?? []"
          :busy="busy !== null"
          @answer="answerFund(fund.fund_name, $event)"
        >
          <button
            type="button"
            class="ic-link mt-2 min-h-11"
            @click="postponeFund(fund.fund_name)"
          >
            Responder depois
          </button>
        </FundQuestion>
      </template>
      <ImportUnrecognized
        v-for="item in asking"
        :key="item.source_symbol"
        :item="item"
        :busy="busy !== null"
        @answer="props.work.answerCode(item.source_symbol, $event)"
        @later="postponed.push(item.source_symbol)"
      >
        Se deixar para depois, importamos o resto e perguntamos de novo no Início.
      </ImportUnrecognized>

      <p
        v-if="nothingNew"
        class="max-w-[65ch]"
      >
        {{ nothingNew }}
      </p>

      <section v-if="papers.length || preview.fixed_income?.reported">
        <h2 class="ic-h2">
          Renda fixa
        </h2>
        <p class="mt-1 mb-2 max-w-[65ch] text-toned">
          O arquivo da B3 não traz a taxa. Depois de salvar, mostramos as que deu para calcular, e você corrige o que precisar.
        </p>
        <ImportPapers
          v-if="papers.length"
          :lines="papers"
        />
      </section>

      <section v-if="funds.length">
        <h2 class="ic-h2 mb-1">
          {{ countOf(funds.length, 'fundo no extrato', 'fundos no extrato') }}
        </h2>
        <ul>
          <TileRow
            v-for="fund in funds"
            :key="fund.fund_name"
            :title="fund.fund_name"
            asset-class="fund"
            :date="fund.balance_date"
            code="Fundo"
          >
            <template #title>
              <span translate="no">{{ fund.fund_name }}</span>
            </template>
            {{ fund.new ? countOf(fund.new, 'movimento novo', 'movimentos novos') : 'Nenhum movimento novo' }}.
            <template v-if="!fund.cnpj && !fund.candidates?.length">
              Não achamos este fundo na CVM. Por enquanto, vale o valor do extrato.
            </template>
            <template v-else-if="postponedFunds.includes(fund.fund_name)">
              Vale o valor do extrato.
              <button
                type="button"
                class="ic-link min-h-6"
                @click="postponedFunds = postponedFunds.filter(name => name !== fund.fund_name)"
              >
                Dizer qual é o fundo
              </button>
            </template>
            <template #end>
              <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
                <template v-if="fund.gross != null">
                  <MoneyValue
                    :value="fund.gross"
                    :decimals="2"
                  />
                  <span
                    v-if="fund.balance_date"
                    class="block text-sm font-normal text-toned"
                  >em {{ formatDay(fund.balance_date) }}</span>
                </template>
              </div>
            </template>
          </TileRow>
        </ul>
      </section>

      <section v-if="preview.new">
        <h2 class="ic-h2 mb-1">
          Bolsa: {{ countOf(preview.new, 'lançamento novo', 'lançamentos novos') }}
        </h2>
        <p
          v-if="similar"
          class="mb-2 max-w-[65ch] text-toned"
        >
          Há linha parecida com uma ordem que você já marcou como executada. Se for o mesmo negócio, corrija a data da ordem antes de salvar, para ele não entrar duas vezes. Se for outro, pode salvar.
        </p>
        <ImportLines :lines="preview.lines" />
      </section>

      <ul
        v-if="Object.keys(answers).length || left.length"
        class="grid gap-1 text-toned"
      >
        <li
          v-for="(symbol, from) in answers"
          :key="from"
        >
          <b translate="no">{{ from }}</b> entra como <b translate="no">{{ symbol }}</b>.
        </li>
        <li
          v-for="item in left"
          :key="item.source_symbol"
        >
          <b translate="no">{{ item.source_symbol }}</b> fica para depois.
          <button
            type="button"
            class="ic-link min-h-6"
            @click="postponed = postponed.filter(from => from !== item.source_symbol)"
          >
            Resolver agora
          </button>
        </li>
      </ul>
    </div>

    <ImportSummary
      :preview="preview"
      class="wide:sticky wide:top-5"
    >
      <UButton
        block
        :loading="busy !== null"
        :label="busy === 'saving' ? 'Salvando…' : busy === 'reading' ? 'Atualizando…' : label"
        @click="emit('save')"
      />
      <UButton
        block
        color="neutral"
        variant="outline"
        :disabled="busy !== null"
        label="Trocar arquivos"
        @click="emit('back')"
      />
      <p
        v-if="action === 'import'"
        class="ic-meta mt-1"
      >
        Dá para desfazer depois.
      </p>
    </ImportSummary>
  </div>
</template>
