<script setup lang="ts">
import type { SalesMonth } from '~/types/portfolio'
import { monthsAround, monthTitle, otherMonths, parseMonth, pickMonth, REVAR_URL } from '~/utils/sales'

/**
 * Aba Vendas e imposto: quanto vendi no mês? Compara com a regra geral e mostra o resultado. O imposto
 * em si não aparece: quem calcula é o ReVar, da Receita.
 */
const route = useRoute()
const router = useRouter()

const wanted = ref(parseMonth(route.query.mes))
/** Só muda quando o mês pedido não está no ano carregado. */
const year = ref(wanted.value ? Number(wanted.value.slice(0, 4)) : null)
const sales = usePortfolioSales(year)

const { resolvedMonth, resolve } = useSalesResolved()
const reminder = computed(() => {
  const found = sales.data.value?.reminder
  return found && found.month !== resolvedMonth.value ? found : null
})

const month = shallowRef<SalesMonth | null>(null)
watch([sales.data, wanted, sales.dimmed], () => {
  const data = sales.data.value
  // Enquanto o outro ano carrega, continua o mês que já estava na tela.
  if (!data || sales.dimmed.value) return
  // Sem escolha, "Já resolvi" não troca o mês na frente da pessoa.
  month.value = pickMonth(data, wanted.value, reminder.value?.month ?? month.value?.month ?? null)
}, { immediate: true })

const around = computed(() => (sales.data.value && month.value ? monthsAround(sales.data.value, month.value.month) : { previous: null, next: null }))
const others = computed(() => (sales.data.value && month.value ? otherMonths(sales.data.value, month.value.month) : []))

const noSales = computed(() => !!month.value && !month.value.not_calculated.length && month.value.groups.every(group => !group.sales_count))

const heading = useTemplateRef<HTMLElement>('heading')
function choose(next: string | null) {
  if (!next || sales.dimmed.value) return
  wanted.value = next
  if (!sales.data.value?.months.some(item => item.month === next)) year.value = Number(next.slice(0, 4))
  void router.replace({ query: { ...route.query, mes: next } })
}
/** Da lista no fim da tela, a pessoa volta ao começo do mês escolhido. */
async function chooseFromList(next: string) {
  choose(next)
  await nextTick()
  heading.value?.focus()
}
async function resolveReminder() {
  if (!reminder.value) return
  resolve(reminder.value.month)
  // O botão sumiu: o foco não pode se perder.
  await nextTick()
  heading.value?.focus({ preventScroll: true })
}

/** Continua focável, para o foco não sumir ao chegar na ponta. */
const OFF = 'cursor-default! bg-surface-2! opacity-50'
</script>

<template>
  <div>
    <DataState
      :source="sales"
      loading-label="Carregando suas vendas…"
      error-title="Não conseguimos carregar suas vendas"
      unavailable-title="Vendas e imposto ainda não estão disponíveis"
    >
      <template #skeleton>
        <div class="grid max-w-[47.5rem] gap-4">
          <USkeleton class="h-6 w-48" />
          <USkeleton class="h-7 w-4/5" />
          <USkeleton class="h-3.5 w-full" />
          <USkeleton class="h-4 w-3/5" />
          <USkeleton class="mt-5 h-20 w-full rounded-panel" />
        </div>
      </template>
      <template #missing>
        <PortfolioInvite heading-level="h2" />
      </template>
      <template #default="{ data }">
        <PortfolioInvite
          v-if="!data.first_transaction_date"
          heading-level="h2"
        />
        <EmptyState
          v-else-if="!data.years_with_sales.length || !month"
          icon="i-ph-receipt-bold"
          title="Você ainda não lançou nenhuma venda."
          description="Quando houver uma, aqui aparecem o total vendido no mês, o resultado e o prejuízo a compensar."
          :actions="[{ label: 'Lançar compra ou venda', to: '/carteira/lancar' }]"
        />
        <div
          v-else
          class="grid grid-cols-[minmax(0,1fr)] items-start gap-9 wide:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] wide:gap-16"
        >
          <div class="grid grid-cols-[minmax(0,1fr)] gap-9">
            <SalesReminder
              v-if="reminder"
              :reminder="reminder"
              @resolved="resolveReminder"
            />
            <section>
              <div class="flex items-center gap-3">
                <UButton
                  color="neutral"
                  variant="outline"
                  size="xl"
                  icon="i-ph-arrow-left-bold"
                  aria-label="Mês anterior"
                  :aria-disabled="!around.previous"
                  :class="around.previous ? '' : OFF"
                  @click="choose(around.previous)"
                />
                <h2
                  ref="heading"
                  tabindex="-1"
                  class="ic-h2 outline-none"
                  aria-live="polite"
                >
                  {{ monthTitle(month.month) }}
                </h2>
                <UButton
                  color="neutral"
                  variant="outline"
                  size="xl"
                  icon="i-ph-arrow-right-bold"
                  aria-label="Próximo mês"
                  :aria-disabled="!around.next"
                  :class="around.next ? '' : OFF"
                  @click="choose(around.next)"
                />
              </div>
              <SalesLimit
                class="mt-3"
                :month="month"
                :limit="data.stock_sales_limit"
                :other-portfolios="data.warnings.includes('other_portfolios')"
              >
                <p
                  v-if="noSales && others[0]"
                  class="mt-1.5 text-toned"
                >
                  A venda mais recente deste ano foi em {{ monthTitle(others[0].month).split(' ')[0]!.toLowerCase() }}.
                  <button
                    type="button"
                    class="ic-link min-h-6"
                    @click="chooseFromList(others[0].month)"
                  >
                    Ver esse mês
                  </button>
                </p>
              </SalesLimit>
            </section>
            <SalesResult :month="month" />
            <SalesLeftOut
              v-if="month.not_calculated.length"
              :sales="month.not_calculated"
            />
          </div>

          <div class="grid grid-cols-[minmax(0,1fr)] gap-9">
            <SalesLosses
              :month="month"
              :since="data.first_transaction_date"
              :may-change="!data.is_complete"
            />
            <SalesOtherMonths
              v-if="others.length"
              :year="data.year"
              :months="others"
              @choose="chooseFromList"
            />
            <section v-if="!reminder">
              <h2 class="ic-h2 mb-3">
                Para calcular e pagar
              </h2>
              <p class="mb-3 max-w-[62ch] text-toned">
                O Investclaro não calcula o imposto. O ReVar, da Receita, é gratuito, faz a conta e emite a guia de pagamento (DARF).
              </p>
              <UButton
                :to="REVAR_URL"
                target="_blank"
                rel="noopener noreferrer"
                color="neutral"
                variant="outline"
                trailing-icon="i-ph-arrow-square-out-bold"
              >
                Conhecer o ReVar<span class="sr-only">, abre em outra aba</span>
              </UButton>
            </section>
          </div>
        </div>
      </template>
    </DataState>
  </div>
</template>
