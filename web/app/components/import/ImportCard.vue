<script setup lang="ts">
import type { ReportType } from '~/types/portfolio'
import { classFill, type WealthClass } from '~/utils/asset-class'

/** Um dos três arquivos: o que traz, onde baixar e se já foi enviado. */
const props = defineProps<{
  type: ReportType
  /** Nomes dos arquivos deste tipo que já foram lidos. */
  sent: readonly string[]
  /** Algum arquivo já foi lido: os cartões que faltam dizem "Falta". */
  started: boolean
  busy: boolean
}>()
const emit = defineEmits<{ replace: [] }>()

const CARDS: Record<ReportType, { title: string, from: string, look: WealthClass, brings: string, text: string }> = {
  movements: {
    title: 'Movimentação', from: 'B3, em Excel', look: 'stock', brings: 'Traz a história',
    text: 'Compras, vendas e proventos desde o começo. É dela que saem os meses e o rendimento.',
  },
  position: {
    title: 'Posição', from: 'B3, em Excel', look: 'fixed_income', brings: 'Traz o valor e o vencimento da renda fixa',
    text: 'Quanto vale hoje cada CDB, LCI, LCA e LIG. Com a Movimentação, o app costuma descobrir a taxa sozinho.',
  },
  funds: {
    title: 'Extrato de fundos', from: 'Do seu banco, em PDF', look: 'fund', brings: 'Traz os fundos',
    text: 'A B3 não mostra fundos de investimento. Por enquanto, lemos o extrato do Inter.',
  },
}
const card = computed(() => CARDS[props.type])
</script>

<template>
  <li class="ic-block overflow-hidden">
    <div
      class="flex items-start justify-between gap-3 px-[1.125rem] py-3.5"
      :class="classFill(card.look)"
    >
      <div>
        <h3 class="text-[1.3125rem] leading-[1.25] font-bold">
          {{ card.title }}
        </h3>
        <p class="text-sm">
          {{ card.from }}
        </p>
      </div>
      <span
        v-if="props.started && (props.sent.length || !props.busy)"
        class="flex items-center gap-1.5 rounded-option bg-surface px-2.5 py-0.5 text-sm leading-6 font-semibold text-default"
      >
        <UIcon
          v-if="props.sent.length"
          name="i-ph-check-bold"
          class="size-4"
          aria-hidden="true"
        />
        {{ props.sent.length ? 'Enviado' : 'Falta' }}
      </span>
    </div>
    <div class="px-[1.125rem] pt-4 pb-5">
      <h4 class="ic-h3">
        {{ card.brings }}
      </h4>
      <p class="mt-1 leading-[1.35] text-toned">
        {{ card.text }}
      </p>
      <div
        v-if="props.sent.length"
        class="mt-4 flex items-start justify-between gap-3"
      >
        <ul class="min-w-0 font-semibold wrap-anywhere">
          <li
            v-for="name in props.sent"
            :key="name"
          >
            {{ name }}
          </li>
        </ul>
        <button
          type="button"
          class="ic-link relative min-h-6 shrink-0 after:absolute after:-inset-2.5"
          :aria-label="`Trocar ${card.title}`"
          :disabled="props.busy"
          @click="emit('replace')"
        >
          Trocar
        </button>
      </div>
      <ol
        v-else
        class="mt-3 list-decimal space-y-1.5 pl-5 leading-[1.3]"
      >
        <template v-if="props.type === 'movements'">
          <li>
            Entre na <a
              href="https://www.investidor.b3.com.br/"
              target="_blank"
              rel="noopener noreferrer"
              class="ic-link"
            >Área do Investidor da B3<span class="sr-only"> (abre em outra aba)</span></a>
          </li>
          <li>Abra <b>Extratos</b> e depois <b>Movimentação</b></li>
          <li>Em <b>Filtrar</b>, escolha o maior período</li>
          <li>Baixe em <b>Excel</b></li>
        </template>
        <template v-else-if="props.type === 'position'">
          <li>Na Área do Investidor, abra <b>Minha carteira</b></li>
          <li>Entre em <b>Visão geral</b></li>
          <li>No fim da página, toque em <b>Ir para posição</b></li>
          <li>Baixe em <b>Excel</b></li>
        </template>
        <template v-else>
          <li>No site do banco, abra seus <b>fundos</b></li>
          <li>Peça o <b>extrato de movimentação</b></li>
          <li>Escolha o maior período</li>
          <li>Baixe em <b>PDF</b></li>
        </template>
      </ol>
    </div>
  </li>
</template>
