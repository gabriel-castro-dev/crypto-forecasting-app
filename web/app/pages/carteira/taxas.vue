<script setup lang="ts">
import type { Paper } from '~/types/portfolio'
import { messageOf } from '~/utils/api-errors'
import { needsRate, paperRate, paperTile } from '~/utils/fixed-income'
import { fullDay } from '~/utils/holdings'
import { changedTerms, rateProblem, rateStateOf, type PaperRateState } from '~/utils/paper-form'

/** Taxas da renda fixa: vários papéis de uma vez, ou só um (`?papel=CODIGO`). "Não sei" é resposta. */
useHead({ title: 'Taxas da renda fixa' })

const route = useRoute()
const api = useApi()
const toast = useToast()
const { ensure } = useRealPortfolio()
const portfolioChanged = usePortfolioChanged()
const fixedIncome = usePortfolioFixedIncome()

const only = computed(() => (typeof route.query.papel === 'string' ? route.query.papel : null))
/** Quem falta primeiro; depois as calculadas; as que a pessoa já informou só uma a uma. */
const papers = computed<Paper[]>(() => {
  const all = fixedIncome.data.value?.papers ?? []
  const one = all.filter(paper => paper.code === only.value)
  if (one.length) return one
  return [...all.filter(needsRate), ...all.filter(paper => paperRate(paper)?.calculated)]
})
const single = computed(() => papers.value.length === 1 && papers.value[0]?.code === only.value)

const states = reactive<Record<string, PaperRateState>>({})
const errors = reactive<Record<string, string | null>>({})
watch(papers, (now) => {
  // O que a pessoa já digitou não se perde quando a lista é atualizada.
  for (const paper of now) states[paper.id] ??= rateStateOf(paper)
}, { immediate: true })

const saving = ref(false)
const problem = ref<string | null>(null)

async function save() {
  problem.value = null
  for (const paper of papers.value) errors[paper.id] = states[paper.id]!.unknown ? null : rateProblem(states[paper.id]!)
  const wrong = papers.value.find(paper => errors[paper.id])
  if (wrong) {
    document.getElementById(`taxa-${wrong.id}-rate`)?.focus()
    return
  }
  const changes = papers.value.flatMap((paper) => {
    const terms = changedTerms(paper, states[paper.id]!)
    return terms ? [{ paper, terms }] : []
  })
  if (!changes.length) {
    await navigateTo('/carteira')
    return
  }
  saving.value = true
  let saved = 0
  try {
    const portfolio_id = await ensure()
    for (const { paper, terms } of changes) {
      await api.put('/api/v1/portfolios/{portfolio_id}/fixed-income/{paper_id}', { params: { path: { portfolio_id, paper_id: paper.id } }, body: terms })
      saved += 1
    }
    toast.add({ title: saved === 1 ? 'Papel atualizado' : `${saved} papéis atualizados`, duration: 6000 })
    await portfolioChanged()
    await navigateTo('/carteira')
  } catch (error) {
    // Gravar de novo os que já foram não muda nada: tocar em Salvar completa o resto.
    problem.value = `${saved ? `${saved} de ${changes.length} foram salvos. ` : ''}${messageOf(error)}`
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <ScreenHeader
      title="Taxas da renda fixa"
      :back="{ label: 'Carteira', to: '/carteira' }"
    />
    <DataState
      :source="fixedIncome"
      loading-label="Carregando sua renda fixa…"
      error-title="Não conseguimos carregar sua renda fixa"
      unavailable-title="Renda fixa ainda não está disponível"
    >
      <template #missing>
        <PortfolioInvite heading-level="h2" />
      </template>
      <EmptyState
        v-if="!papers.length"
        icon="i-ph-check-circle-bold"
        title="Nenhuma taxa para informar"
        description="Para mudar a taxa de um papel, abra a ficha dele na Carteira."
        :actions="[{ label: 'Ver carteira', to: '/carteira' }]"
      />
      <form
        v-else
        class="grid max-w-[51.25rem] grid-cols-[minmax(0,1fr)]"
        :class="papers.length > 1 ? 'big:max-w-none big:grid-cols-2 big:gap-x-14' : ''"
        novalidate
        @submit.prevent="save"
      >
        <p class="col-span-full max-w-[60ch] text-[1.0625rem]">
          A taxa está no comprovante da aplicação, no site ou no aplicativo do banco. Sem ela, o papel conta pelo valor aplicado.
        </p>
        <AppNotice
          v-if="problem"
          class="col-span-full mt-5"
          kind="error"
          title="Não conseguimos salvar tudo"
          :description="problem"
        />
        <section
          v-for="paper in papers"
          :key="paper.id"
          class="grid grid-cols-[3.875rem_minmax(0,1fr)] content-start items-start gap-x-3.5 gap-y-4 border-b border-line py-6 last-of-type:border-b-0"
          :aria-labelledby="`titulo-${paper.id}`"
        >
          <ClassTile
            asset-class="fixed_income"
            :code="paperTile(paper.kind)"
          />
          <div class="self-center">
            <h2
              :id="`titulo-${paper.id}`"
              class="ic-h2-2"
            >
              {{ paper.name }}
            </h2>
            <p class="text-toned">
              {{ paper.maturity_date ? `Vence em ${fullDay(paper.maturity_date)}.` : 'Vencimento não informado.' }}
              <b
                v-if="paperRate(paper)?.calculated"
                class="font-semibold text-default"
              >Taxa calculada pelo app.</b>
              <template v-else-if="paper.invested != null">
                Você aplicou <MoneyValue
                  :value="paper.invested"
                  :decimals="2"
                  personal
                />.
              </template>
            </p>
          </div>
          <div class="grid gap-3 max-md:col-span-2 md:col-start-2">
            <template v-if="states[paper.id]!.unknown">
              <p>
                Tudo bem. Ele conta pelo valor aplicado até você informar.
                <button
                  type="button"
                  class="ic-link min-h-11"
                  @click="states[paper.id]!.unknown = false"
                >
                  Informar agora
                </button>
              </p>
            </template>
            <template v-else>
              <EntryRateInput
                :id="`taxa-${paper.id}`"
                v-model:indexer="states[paper.id]!.indexer"
                v-model:rate="states[paper.id]!.rate"
                :error="errors[paper.id]"
                :help="paperRate(paper)?.calculated ? 'Se corrigir, vale a sua.' : undefined"
                :disabled="saving"
                @update:rate="errors[paper.id] = null"
                @update:indexer="errors[paper.id] = null"
              />
            </template>
            <UFormField
              v-if="paper.kind !== 'treasury' && (single || !paper.maturity_date)"
              label="Vencimento"
              :name="`vencimento-${paper.id}`"
              class="md:w-1/2 md:pr-2"
            >
              <UInput
                v-model="states[paper.id]!.maturity"
                type="date"
                min="1990-01-01"
                max="2100-12-31"
                :disabled="saving"
                class="w-full"
              />
            </UFormField>
            <button
              v-if="!paperRate(paper)?.calculated && !states[paper.id]!.unknown"
              type="button"
              class="ic-link min-h-11 justify-self-start"
              @click="states[paper.id]!.unknown = true; errors[paper.id] = null"
            >
              Não sei a taxa
            </button>
          </div>
        </section>
        <div class="col-span-full flex flex-wrap items-center gap-x-[1.375rem] gap-y-3">
          <UButton
            type="submit"
            :loading="saving"
            :label="saving ? 'Salvando…' : papers.length === 1 ? 'Salvar' : 'Salvar taxas'"
          />
          <p class="ic-meta">
            Também aceita CDI +, prefixado, IPCA + e Selic +.
          </p>
        </div>
      </form>
    </DataState>
  </div>
</template>
