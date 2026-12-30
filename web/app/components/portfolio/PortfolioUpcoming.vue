<script setup lang="ts">
import type { PortfolioIncome } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { splitUpcoming, taxNote } from '~/utils/portfolio'

/** "Você vai receber": próximos 30 dias. No Início, até 5 linhas e o link para a aba. */
const props = withDefaults(defineProps<{ income: PortfolioIncome, limit?: number }>(), { limit: undefined })

const soon = computed(() => splitUpcoming(props.income.upcoming, props.income.upcoming_30d_until).soon)
const shown = computed(() => soon.value.slice(0, props.limit))
</script>

<template>
  <section>
    <div class="mb-3 flex items-center gap-1">
      <h2 class="ic-h2">
        Você vai receber
      </h2>
      <HelpTip
        v-if="soon.length"
        term="ter até"
        text="“Ter até” é a data-com: quem tem o ativo no fim deste dia recebe o provento."
      />
    </div>
    <div class="ic-panel">
      <template v-if="soon.length">
        <div class="border-b border-line px-4 pt-4 pb-3 md:px-5">
          <p class="text-toned">
            <MoneyValue
              class="text-[1.375rem] font-semibold text-default"
              :value="props.income.upcoming_30d.amount"
              personal
              :decimals="2"
            />
            até {{ formatDay(props.income.upcoming_30d_until) }}
          </p>
          <p class="text-sm text-toned">
            {{ taxNote(soon) }}
          </p>
        </div>
        <ul>
          <PortfolioIncomeRow
            v-for="(row, i) in shown"
            :key="i"
            :row="row"
          />
        </ul>
      </template>
      <p
        v-else
        class="px-4 py-4 text-toned md:px-5"
      >
        {{ props.income.has_announcements
          ? `Nenhum pagamento anunciado para você até ${formatDay(props.income.upcoming_30d_until)}.`
          : 'Os proventos anunciados ainda não estão disponíveis. Por enquanto, mostramos só o que você já recebeu, pelo arquivo da B3.' }}
      </p>
    </div>
    <UButton
      v-if="props.limit !== undefined"
      to="/carteira?aba=proventos"
      variant="ghost"
      class="mt-1 -ml-2.5"
      label="Ver proventos"
    />
  </section>
</template>
