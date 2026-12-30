<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { CLASS_LOOK, WEALTH_CLASSES } from '~/utils/asset-class'
import { formatPercent } from '~/utils/format'
import { formatShare } from '~/utils/br-format'
import { COLUMNS, GROUPS, MONTHS, MOVED, NEW_PORTFOLIO, NOTICES, type SampleRow } from './dados'

/** Mostra cada componente comum da v5. As propriedades estão em docs/design/componentes-v5.md. */
useHead({ title: 'Amostra dos componentes' })

const TABS = ['O que tenho', 'Desempenho', 'Proventos', 'Risco', 'Vendas e imposto']
const tabs = TABS.map((label, i) => ({ label, to: '/amostra', active: i === 0 }))
const TERMS = [{ value: '1m', label: '1 mês' }, { value: '3m', label: '3 meses' }, { value: '1a', label: '1 ano' }] as const
const term = ref<'1m' | '3m' | '1a'>('3m')

const selected = ref<SampleRow | null>(null)
const detailOpen = ref(false)
const isDesk = useMediaQuery('(min-width: 1361px)')
const beside = computed(() => detailOpen.value && isDesk.value)
function select(row: SampleRow) {
  selected.value = row
  detailOpen.value = true
}
const selectedClass = computed(() => GROUPS.find(group => group.rows.some(row => row.key === selected.value?.key))?.assetClass)
const tone = (value: number) => (value < 0 ? 'text-fall' : 'text-rise')
const TOTAL = { invested: 76487.9, value: 86370.14, result: 9882.24 } as Record<string, number>
</script>

<template>
  <div>
    <ScreenHeader
      title="Amostra dos componentes"
      portfolio
    >
      <template #actions>
        <UButton
          color="neutral"
          variant="outline"
          label="Atualizar pela B3"
          class="max-md:hidden"
        />
        <PortfolioAddMenu />
      </template>
    </ScreenHeader>

    <LinkTabs
      label="Partes da carteira"
      :items="tabs"
    />

    <div
      class="items-start gap-7"
      :class="beside ? 'grid grid-cols-[minmax(0,1fr)_330px]' : ''"
    >
      <GroupedTable
        label="Seus papéis"
        :columns="COLUMNS"
        :groups="GROUPS"
        :selected="detailOpen ? selected?.key : null"
        :compact="beside"
        @select="select"
      >
        <template #cell="{ row, column, compact }">
          <MoneyValue
            v-if="column.key === 'invested'"
            :value="row.invested"
            plain
            personal
          />
          <template v-else-if="column.key === 'value'">
            <MoneyValue
              class="text-[1.03125rem] font-bold"
              :value="row.value"
              plain
              personal
            />
            <span
              v-if="row.result === null && !compact"
              class="block text-sm text-toned"
            >valor aplicado</span>
          </template>
          <template v-else-if="column.key === 'result'">
            <span
              v-if="row.result === null"
              class="font-semibold underline underline-offset-3"
            >{{ compact ? 'Sem taxa' : 'Informar taxa' }}</span>
            <span
              v-else
              :class="tone(row.result)"
            >
              <MoneyValue
                :value="row.result"
                plain
                personal
                sign
              />
              <span
                v-if="!compact"
                class="block text-sm"
              >{{ formatPercent(row.result / row.invested * 100, 1) }}</span>
            </span>
          </template>
          <ChangeValue
            v-else-if="column.key === 'day'"
            :value="row.day"
          />
          <template v-else>
            {{ formatShare(row.weight) }}
          </template>
        </template>
        <template #total="{ column }">
          <span v-if="column.key === 'weight'">100%</span>
          <ChangeValue
            v-else-if="column.key === 'day'"
            :value="0.12"
          />
          <MoneyValue
            v-else
            :class="column.key === 'result' ? 'text-rise' : ''"
            :value="TOTAL[column.key]"
            :sign="column.key === 'result'"
            plain
            personal
          />
        </template>
        <template #mobile="{ row }">
          <MoneyValue
            class="block text-[1.03125rem] font-bold"
            :value="row.value"
            plain
            personal
          />
          <span
            v-if="row.result === null"
            class="text-sm font-semibold underline underline-offset-3"
          >Informar taxa</span>
          <MoneyValue
            v-else
            class="text-sm"
            :class="tone(row.result)"
            :value="row.result"
            plain
            personal
            sign
          />
        </template>
      </GroupedTable>

      <DetailPanel
        v-model:open="detailOpen"
        class="desk:mt-7"
        :title="selected?.title ?? ''"
        :asset-class="selectedClass"
      >
        <template #value>
          <MoneyValue
            :value="selected?.value"
            personal
          />
        </template>
        <template #note>
          valor de 29/12
        </template>
        <div class="mb-4 grid grid-cols-[62px_minmax(0,1fr)] gap-3.5 leading-[1.35]">
          <ClassTile
            :asset-class="selectedClass"
            date="2027-01-22"
          />
          <p><b>Vence em 23 dias.</b> Cerca de R$&nbsp;8.690 voltam para a sua conta, sem imposto de renda.</p>
        </div>
        <dl class="ic-facts mb-2">
          <dt>Você aplicou</dt>
          <dd>
            <MoneyValue
              :value="selected?.invested"
              personal
            />
          </dd>
          <dt>Peso na carteira</dt>
          <dd>{{ formatShare(selected?.weight) }}</dd>
        </dl>
        <template #actions>
          <UButton
            color="neutral"
            variant="outline"
            label="Corrigir dados"
          />
        </template>
      </DetailPanel>
    </div>

    <div class="mt-11 grid gap-x-13 gap-y-11 desk:grid-cols-[776px_minmax(0,1fr)]">
      <section class="min-w-0">
        <h2 class="ic-h2 mb-2">
          Quanto rendeu em cada mês
        </h2>
        <MonthBars :months="MONTHS" />
        <p class="ic-meta mt-3.5">
          Com os proventos recebidos. Embaixo de cada mês, o valor da carteira em mil reais.
        </p>
      </section>
      <section>
        <h2 class="ic-h2">
          Para ver agora
        </h2>
        <ul class="mt-3">
          <NoticeItem
            v-for="(item, i) in NOTICES.slice(0, 2)"
            :key="item.key"
            :notice="item"
            look="now"
          >
            <template #actions>
              <UButton
                :color="i ? 'neutral' : 'primary'"
                :variant="i ? 'outline' : 'solid'"
                :label="i ? 'Ver a LCI' : 'Já executei'"
              />
              <UButton
                v-if="!i"
                color="neutral"
                variant="outline"
                label="Ver ordem"
              />
            </template>
          </NoticeItem>
        </ul>
      </section>
      <section class="min-w-0">
        <h2 class="ic-h2 mb-2">
          Carteira nova
        </h2>
        <MonthBars
          :months="NEW_PORTFOLIO"
          :height="290"
          start-note="Sua carteira começou em março."
        />
      </section>
      <section>
        <h2 class="ic-h2-2 mb-3">
          O que mexeu no último pregão
        </h2>
        <AssetBars :items="MOVED" />
      </section>
      <section>
        <h2 class="ic-h2-2 mb-3">
          Avisos do sino
        </h2>
        <ul class="grid max-w-[460px] gap-1">
          <NoticeItem
            v-for="(item, i) in NOTICES"
            :key="item.key"
            :notice="item"
            :look="i < 2 ? 'short' : 'full'"
          />
        </ul>
      </section>
      <section>
        <h2 class="ic-h2-2 mb-3">
          Classes
        </h2>
        <div class="flex flex-wrap gap-2">
          <ClassTag
            v-for="key in WEALTH_CLASSES"
            :key="key"
            :asset-class="key"
            :code="CLASS_LOOK[key].label"
          />
        </div>
        <div class="mt-3 flex flex-wrap items-end gap-2">
          <ClassTile
            asset-class="fii"
            date="2027-01-14"
            size="sm"
          />
          <ClassTile
            asset-class="fixed_income"
            code="Taxa"
          />
          <ClassTile code="Regra" />
        </div>
      </section>
      <section class="grid content-start gap-4">
        <h2 class="ic-h2-2">
          Botões e campos
        </h2>
        <div class="flex flex-wrap gap-2">
          <UButton label="Principal" />
          <UButton
            color="neutral"
            variant="outline"
            label="Secundário"
          />
          <UButton
            variant="ghost"
            label="Texto"
          />
          <UButton
            color="error"
            variant="outline"
            label="Apagar"
          />
          <UButton
            disabled
            label="Desligado"
          />
          <UButton
            loading
            label="Salvando…"
          />
        </div>
        <SegmentedControl
          v-model="term"
          class="justify-self-start"
          label="Prazo"
          :options="TERMS"
        />
        <UFormField
          label="Quantidade"
          help="Quantas ações você comprou."
        >
          <UInput
            placeholder="100"
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="Preço"
          error="Informe um preço maior que zero."
        >
          <UInput
            model-value="0"
            class="w-full"
          />
        </UFormField>
        <USwitch label="Modo avançado" />
      </section>
      <section class="grid content-start gap-4">
        <h2 class="ic-h2-2">
          Faixas de aviso
        </h2>
        <AppNotice
          kind="next"
          title="Preços parados em 23/12"
          description="O valor pode ter mudado."
        />
        <AppNotice
          kind="error"
          title="Não conseguimos salvar"
          description="Confira a conexão e tente de novo."
        />
        <AppNotice
          kind="done"
          title="Carteira atualizada"
          description="34 lançamentos importados."
        />
      </section>
      <section class="grid content-start gap-4">
        <EmptyState
          title="Nenhuma ordem por aqui"
          description="As ordens que você preparar aparecem nesta lista."
          icon="i-ph-receipt-bold"
          :actions="[{ label: 'Nova ordem', to: '/ordens/nova' }]"
        />
      </section>
      <section class="grid content-start gap-4">
        <ErrorState
          title="Não conseguimos carregar seus proventos"
          description="Seus dados estão salvos. Tente de novo."
        />
        <div class="grid gap-3">
          <USkeleton class="h-14 w-full" />
          <USkeleton class="h-4 w-2/3" />
        </div>
      </section>
    </div>
  </div>
</template>
