<script setup lang="ts">
import { useFileDialog } from '@vueuse/core'
import type { Paper, ReportType } from '~/types/portfolio'
import { needsRate, paperRate } from '~/utils/fixed-income'
import { countOf, importAction, missingTitle, REPORTS } from '~/utils/import-files'

/** Enviar arquivos: escolher já lê; com os três, a conferência abre sozinha; salvar mostra as taxas. */
const work = useImport()
const { files, preview, refused, busy, problem, sent, hasAll } = work

const step = ref<'files' | 'review' | 'done'>('files')
const title = computed(() => ({ files: 'Enviar arquivos', review: 'Conferir antes de salvar', done: 'Carteira atualizada' })[step.value])
useHead({ title })

const page = useTemplateRef<HTMLElement>('page')
const notice = useTemplateRef<HTMLElement>('notice')
/** Cada passo troca a tela inteira: o foco vai para o título novo. */
async function go(to: typeof step.value) {
  step.value = to
  await nextTick()
  page.value?.querySelector<HTMLElement>('h1')?.focus()
  window.scrollTo({ top: 0 })
}

let replacing: ReportType | undefined
const { open, onChange } = useFileDialog({
  accept: '.xlsx,.pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/pdf',
  multiple: true,
  reset: true,
})
function choose(type?: ReportType) {
  if (busy.value) return
  replacing = type
  open()
}
onChange((chosen) => {
  if (chosen?.length) void add([...chosen], replacing)
})

async function add(chosen: File[], replace?: ReportType) {
  await work.add(chosen, replace)
  if (problem.value || refused.value.length) {
    await nextTick()
    notice.value?.focus()
  } else if (hasAll.value) {
    await go('review')
  }
}

const api = useApi()
const { find } = useRealPortfolio()
const papers = shallowRef<Paper[]>([])

async function save() {
  if (!preview.value || importAction(preview.value) === 'nothing') {
    await navigateTo('/carteira')
    return
  }
  const broughtPapers = !!(preview.value.fixed_income?.new || preview.value.fixed_income?.reported)
  if (!await work.save()) {
    await nextTick()
    notice.value?.focus()
    return
  }
  papers.value = broughtPapers ? await papersToCheck() : []
  if (papers.value.length) await go('done')
  else await navigateTo('/carteira')
}

/** Já está salvo: se as taxas não vierem, a pessoa segue para a Carteira. */
async function papersToCheck(): Promise<Paper[]> {
  try {
    const id = await find()
    if (!id) return []
    const { papers: held } = await api.get('/api/v1/portfolios/{portfolio_id}/fixed-income', { params: { path: { portfolio_id: id } } })
    return held.filter(paper => needsRate(paper) || paperRate(paper)?.calculated)
  } catch {
    return []
  }
}

// Sair para corrigir uma taxa não pode mostrar "Carteira atualizada" de novo na Carteira.
const lastImport = useLastImport()
onBeforeRouteLeave((to) => {
  if (step.value === 'done' && to.path !== '/carteira') lastImport.value = null
})
</script>

<template>
  <div ref="page">
    <ScreenHeader
      :title="title"
      :back="{ label: 'Carteira', to: '/carteira' }"
    />

    <div class="grid grid-cols-[minmax(0,1fr)] gap-6">
      <div
        v-if="step !== 'done' && (problem || refused.length)"
        ref="notice"
        tabindex="-1"
        class="grid max-w-[51.25rem] gap-3 outline-none"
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
        </AppNotice>
      </div>

      <template v-if="step === 'files'">
        <ImportDrop
          :busy="busy !== null"
          :has-files="files.length > 0"
          @files="add"
          @choose="choose()"
        />
        <section class="mt-2">
          <h2 class="ic-h2-2 mb-3">
            {{ missingTitle(sent) }}
          </h2>
          <ul class="grid items-start gap-3 wide:grid-cols-3 wide:items-stretch">
            <ImportCard
              v-for="type in REPORTS"
              :key="type"
              :type="type"
              :sent="sent[type]"
              :started="files.length > 0"
              :busy="busy !== null"
              @replace="choose(type)"
            />
          </ul>
        </section>
        <div class="flex flex-wrap items-center gap-x-[1.375rem] gap-y-3">
          <UButton
            v-if="preview"
            :disabled="busy !== null"
            :label="`Conferir ${countOf(files.length, 'arquivo', 'arquivos')}`"
            @click="go('review')"
          />
          <p class="ic-meta min-w-0 flex-1 basis-80">
            {{ preview && !hasAll ? 'Pode seguir sem o que falta e enviar depois.' : preview ? '' : 'Tem só um deles? Pode enviar assim mesmo e completar depois.' }}
            Lemos e descartamos os arquivos: CPF e número de conta não são guardados.
            <NuxtLink
              to="/carteira/lancar"
              class="ic-link text-default"
            >Prefiro lançar à mão</NuxtLink>
          </p>
        </div>
      </template>
      <ImportReview
        v-else-if="step === 'review'"
        :work="work"
        @save="save"
        @back="go('files')"
      />
      <ImportDone
        v-else
        :papers="papers"
      />
    </div>
  </div>
</template>
