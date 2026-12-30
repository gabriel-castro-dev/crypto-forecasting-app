<script setup lang="ts">
import type { ImportPreview, ImportResult, Resolution } from '~/types/portfolio'
import { messageOf, unwrapApiError } from '~/utils/api-errors'
import { formatDay, formatMoney } from '~/utils/br-format'
import { checkFiles, countOf, importAction, importForm, leftOutReasons, newEntries, newInFunds, toResolutions, type RefusedFile } from '~/utils/import-files'

/**
 * Importar em uma tela: escolher já envia, conferir, salvar. Os arquivos ficam só na memória
 * desta página e vão de novo ao confirmar, porque o servidor lê e descarta.
 */
const api = useApi()
const { ensure } = useRealPortfolio()
const portfolioChanged = usePortfolioChanged()
const lastImport = useLastImport()

const files = shallowRef<File[]>([])
const preview = shallowRef<ImportPreview | null>(null)
const refused = shallowRef<RefusedFile[]>([])
/** Código do arquivo → código atual, conforme a pessoa responde. */
const answers = ref<Record<string, string>>({})
const postponed = ref<string[]>([])
const busy = ref<'reading' | 'saving' | null>(null)
const problem = ref<{ title: string, detail: string } | null>(null)

const title = computed(() => (preview.value ? 'Conferir antes de salvar' : 'Trazer carteira da B3'))
useHead({ title })

const notice = useTemplateRef<HTMLElement>('notice')
const review = useTemplateRef<HTMLElement>('review')
const found = useTemplateRef<HTMLElement>('found')

const waiting = computed(() => preview.value?.unrecognized_symbols ?? [])
const asking = computed(() => waiting.value.filter(item => !postponed.value.includes(item.source_symbol)))
const left = computed(() => waiting.value.filter(item => postponed.value.includes(item.source_symbol)))
const rejected = computed(() => preview.value?.files.flatMap(file => (file.rejected ?? []).map(row => ({ ...row, file: file.file_name }))) ?? [])
const leftOut = computed(() => (preview.value ? leftOutReasons(preview.value) : []))
const ignored = computed(() => leftOut.value.reduce((sum, { count }) => sum + count, 0))
const papers = computed(() => preview.value?.fixed_income?.lines ?? [])
const existing = computed(() => (preview.value ? preview.value.existing + (preview.value.fixed_income?.existing ?? 0) : 0))
const similar = computed(() => preview.value?.lines.some(line => line.possible_duplicate_of) ?? false)
const funds = computed(() => preview.value?.funds ?? [])
const action = computed(() => (preview.value ? importAction(preview.value) : 'nothing'))
const actionLabel = computed(() => ({
  import: preview.value && newInFunds(preview.value) ? 'Importar tudo' : `Importar ${preview.value ? newEntries(preview.value) : ''}`,
  later: 'Guardar para depois',
  check: 'Conferir quantidades',
  nothing: 'Ver carteira',
}[action.value]))

/** Em 503 o problema não é o arquivo, e a mensagem diz isso. */
function problemOf(title: string, error: unknown) {
  return unwrapApiError(error)?.kind === 'unavailable'
    ? { title: 'A importação ainda não está disponível', detail: 'O problema não é o seu arquivo. Tente de novo mais tarde.' }
    : { title, detail: messageOf(error) }
}

async function post<T>(path: '/preview' | '', resolutions: Resolution[], portfolioId: string): Promise<T> {
  // O tipo gerado descreve arquivo como texto; quem envia é o FormData do navegador.
  const body = importForm(files.value, resolutions) as never
  const init = { params: { path: { portfolio_id: portfolioId } }, body }
  return (path
    ? await api.post('/api/v1/portfolios/{portfolio_id}/imports/preview', init)
    : await api.post('/api/v1/portfolios/{portfolio_id}/imports', init)) as T
}

async function read(resolutions: Resolution[]) {
  const id = await ensure()
  const answer = await post<ImportPreview>('/preview', resolutions, id)
  const errors = answer.files.filter(file => file.error)
  // A API recusa a importação inteira por um arquivo ruim: ele sai da lista e o resto segue.
  refused.value = [...refused.value, ...errors.map(file => ({ name: file.file_name, reason: file.error ?? '' }))]
  const bad = new Set(errors.map(file => file.file_name))
  files.value = files.value.filter(file => !bad.has(file.name))
  preview.value = files.value.length ? answer : null
}

async function choose(chosen: File[]) {
  const checked = checkFiles(chosen)
  files.value = checked.accepted
  refused.value = checked.refused
  preview.value = null
  answers.value = {}
  postponed.value = []
  problem.value = checked.problem ? { title: 'São arquivos demais', detail: checked.problem } : null
  if (files.value.length && !problem.value) {
    busy.value = 'reading'
    try {
      await read([])
    } catch (error) {
      problem.value = problemOf('Não conseguimos ler os arquivos', error)
    } finally {
      busy.value = null
    }
  }
  await nextTick()
  ;(preview.value ? review.value ?? found.value : notice.value)?.focus()
}

async function answer(source: string, symbol: string) {
  const before = answers.value
  answers.value = { ...before, [source]: symbol }
  busy.value = 'reading'
  problem.value = null
  try {
    await read(toResolutions(answers.value))
  } catch (error) {
    answers.value = before
    problem.value = problemOf(`Não conseguimos trocar ${source} por ${symbol}`, error)
  } finally {
    busy.value = null
  }
  await nextTick()
  ;(problem.value ? notice.value : review.value ?? found.value)?.focus()
}

async function save() {
  if (action.value === 'nothing') {
    await navigateTo('/carteira')
    return
  }
  busy.value = 'saving'
  problem.value = null
  try {
    const id = await ensure()
    const result = await post<ImportResult>(
      '', toResolutions(answers.value, waiting.value.map(item => item.source_symbol)), id,
    )
    lastImport.value = {
      portfolioId: id,
      batchId: result.batch_id ?? null,
      imported: result.imported + (result.fixed_income_imported ?? 0) + (result.fund_movements ?? 0),
    }
    await portfolioChanged()
    await navigateTo('/carteira')
  } catch (error) {
    problem.value = problemOf('Não conseguimos salvar a importação', error)
    await nextTick()
    notice.value?.focus()
  } finally {
    busy.value = null
  }
}

function restart() {
  files.value = []
  preview.value = null
  refused.value = []
  problem.value = null
}
</script>

<template>
  <div>
    <ScreenHeader
      :title="title"
      :back="{ label: 'Carteira', to: '/carteira' }"
    />

    <div class="grid grid-cols-[minmax(0,1fr)] gap-6">
      <div
        v-if="problem || refused.length"
        ref="notice"
        tabindex="-1"
        class="grid max-w-[720px] gap-3 outline-none"
      >
        <AppNotice
          v-if="problem"
          kind="error"
          :title="problem.title"
          :description="problem.detail"
        />
        <AppNotice
          v-if="refused.length"
          kind="error"
          :title="refused.length === 1 ? 'Um arquivo ficou de fora' : `${refused.length} arquivos ficaram de fora`"
        >
          <ul class="grid gap-1">
            <li
              v-for="file in refused"
              :key="file.name"
              class="wrap-anywhere"
            >
              {{ file.reason }}
            </li>
          </ul>
          <template
            v-if="preview"
            #actions
          >
            <UButton
              color="neutral"
              variant="outline"
              label="Escolher outro arquivo"
              @click="restart"
            />
          </template>
        </AppNotice>
      </div>

      <template v-if="!preview">
        <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-7 wide:grid-cols-[minmax(0,1.75fr)_minmax(300px,1fr)] wide:gap-10">
          <ImportDrop
            :busy="busy !== null"
            @files="choose"
          />
          <ImportHelp />
        </div>
        <div>
          <p class="text-toned">
            Prefere digitar?
            <NuxtLink
              to="/carteira/lancar"
              class="ic-link"
            >Lançar compra ou venda</NuxtLink>
          </p>
          <p class="ic-meta mt-2">
            Por enquanto, a Carteira reúne só investimentos da B3.
          </p>
        </div>
      </template>

      <template v-else>
        <ImportUnrecognized
          v-for="item in asking"
          :key="item.source_symbol"
          :item="item"
          :busy="busy !== null"
          @answer="answer(item.source_symbol, $event)"
          @later="postponed.push(item.source_symbol)"
        >
          Se deixar para depois, importamos o resto e perguntamos de novo no Início.
        </ImportUnrecognized>

        <section v-if="funds.length">
          <h2
            ref="found"
            tabindex="-1"
            class="ic-h2 mb-3 outline-none"
          >
            {{ countOf(funds.length, 'fundo no extrato', 'fundos no extrato') }}
          </h2>
          <ul class="grid gap-3">
            <li
              v-for="fund in funds"
              :key="fund.fund_name"
              class="wrap-anywhere"
            >
              <b translate="no">{{ fund.fund_name }}</b>
              <p class="text-toned">
                <template v-if="fund.gross != null && fund.balance_date">
                  {{ formatMoney(fund.gross) }} em {{ formatDay(fund.balance_date) }}.
                </template>
                {{ fund.new ? `${countOf(fund.new, 'movimento novo', 'movimentos novos')}.` : 'Nenhum movimento novo.' }}
                <template v-if="!fund.cnpj">
                  Não achamos este fundo na CVM. Por enquanto, vale o valor do extrato.
                </template>
              </p>
            </li>
          </ul>
        </section>

        <section v-if="!funds.length || newEntries(preview) || existing || preview.unrecognized || rejected.length || ignored">
          <div class="mb-3 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2
              ref="review"
              tabindex="-1"
              class="ic-h2 outline-none"
            >
              {{ newEntries(preview) ? countOf(newEntries(preview), 'lançamento novo', 'lançamentos novos') : 'Nenhum lançamento novo' }}
            </h2>
            <p
              v-if="existing && newEntries(preview)"
              class="text-[0.9375rem] text-toned"
            >
              {{ existing === 1 ? '1 já estava na carteira e não será repetido' : `${existing} já estavam na carteira e não serão repetidos` }}
            </p>
          </div>
          <p
            v-if="similar"
            class="mb-3 max-w-[65ch] text-toned"
          >
            Há linha parecida com uma ordem que você já marcou como executada. Se for o mesmo negócio, corrija a data da ordem antes de importar, para ele não entrar duas vezes. Se for outro, pode importar.
          </p>
          <ImportLines
            v-if="preview.new"
            :lines="preview.lines"
          />
          <template v-if="papers.length">
            <h3 class="mt-5 mb-2 font-semibold">
              Renda fixa
            </h3>
            <ImportPapers :lines="papers" />
          </template>
          <p
            v-if="!newEntries(preview)"
            class="max-w-[65ch] text-toned"
          >
            {{ action === 'check'
              ? 'Vamos usar o arquivo de Posição para conferir se as suas quantidades batem com as da B3.'
              : action === 'later' ? 'Guardamos o que não reconhecemos e perguntamos de novo no Início.' : 'Tudo deste arquivo já está na sua carteira.' }}
          </p>

          <ul class="mt-3 grid gap-1 text-[0.9375rem] text-toned">
            <li
              v-for="(symbol, source) in answers"
              :key="source"
            >
              <b translate="no">{{ source }}</b> entra como <b translate="no">{{ symbol }}</b>.
            </li>
            <li
              v-for="item in left"
              :key="item.source_symbol"
            >
              <b translate="no">{{ item.source_symbol }}</b> fica para depois.
              <button
                type="button"
                class="ic-link min-h-6"
                @click="postponed = postponed.filter(source => source !== item.source_symbol)"
              >
                Resolver agora
              </button>
            </li>
          </ul>

          <details
            v-if="ignored"
            class="mt-3"
          >
            <summary class="ic-link min-h-11 cursor-pointer content-center text-[0.9375rem]">
              {{ ignored === 1 ? '1 linha ficou de fora' : `${ignored} linhas ficaram de fora` }}. Ver por quê
            </summary>
            <ul class="mt-1 grid gap-1 text-[0.9375rem] text-toned">
              <li
                v-for="item in leftOut"
                :key="item.reason"
              >
                {{ countOf(item.count, 'linha', 'linhas') }}: {{ item.reason }}.
              </li>
            </ul>
          </details>

          <details
            v-if="rejected.length"
            class="mt-3"
          >
            <summary class="ic-link min-h-11 cursor-pointer content-center text-[0.9375rem]">
              {{ rejected.length === 1 ? '1 linha não pôde ser lida' : `${rejected.length} linhas não puderam ser lidas` }}
            </summary>
            <ul class="mt-1 grid gap-1 text-[0.9375rem] text-toned">
              <li
                v-for="row in rejected"
                :key="`${row.file}${row.row}`"
                class="wrap-anywhere"
              >
                Linha {{ row.row }} de {{ row.file }}: {{ row.reason }}.
              </li>
            </ul>
          </details>
        </section>

        <div class="grid grid-cols-2 gap-3 md:flex">
          <UButton
            :loading="busy === 'saving'"
            :disabled="busy !== null"
            :label="busy === 'saving' ? 'Importando…' : busy === 'reading' ? 'Atualizando…' : actionLabel"
            @click="save"
          />
          <UButton
            color="neutral"
            variant="outline"
            :disabled="busy !== null"
            label="Trocar arquivo"
            @click="restart"
          />
        </div>
      </template>
    </div>
  </div>
</template>
