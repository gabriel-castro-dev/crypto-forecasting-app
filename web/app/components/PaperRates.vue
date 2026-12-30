<script setup lang="ts">
import type { Paper } from '~/types/portfolio'
import { needsRate, paperRate, paperTile, rateText } from '~/utils/fixed-income'
import { fullDay } from '~/utils/holdings'

/** Taxas calculadas, com "Corrigir", e as que só a pessoa sabe. */
const props = defineProps<{ papers: readonly Paper[] }>()
const calculated = computed(() => props.papers.some(paper => paperRate(paper)?.calculated))
const link = (paper: Paper) => ({ path: '/carteira/taxas', query: { papel: paper.code } })
</script>

<template>
  <section v-if="props.papers.length">
    <h2 class="ic-h2">
      {{ calculated ? 'Taxas que o app calculou' : 'Faltam as taxas' }}
    </h2>
    <p class="mt-1 mb-1.5 max-w-[65ch] text-toned">
      {{ calculated
        ? 'O arquivo da B3 não traz a taxa. Comparamos o valor aplicado com o de hoje. Se corrigir, vale a sua.'
        : 'O arquivo da B3 não traz a taxa. Até você informar, o papel conta pelo valor aplicado.' }}
    </p>
    <ul>
      <TileRow
        v-for="paper in props.papers"
        :key="paper.id"
        :title="paper.name"
        asset-class="fixed_income"
        :code="paperTile(paper.kind)"
      >
        {{ paper.maturity_date ? `Vence em ${fullDay(paper.maturity_date)}` : 'Vencimento não informado' }}
        <template #end>
          <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
            <UButton
              v-if="needsRate(paper)"
              color="neutral"
              variant="outline"
              :to="link(paper)"
              label="Informar taxa"
              :aria-label="`Informar taxa: ${paper.name}`"
            />
            <template v-else-if="paperRate(paper)">
              {{ rateText(paperRate(paper)!.indexer, paperRate(paper)!.rate) }}
              <span class="block text-sm font-normal text-toned">calculada. <NuxtLink
                :to="link(paper)"
                class="ic-link"
                :aria-label="`Corrigir a taxa: ${paper.name}`"
              >Corrigir</NuxtLink></span>
            </template>
          </div>
        </template>
      </TileRow>
    </ul>
  </section>
</template>
