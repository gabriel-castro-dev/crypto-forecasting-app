<script setup lang="ts">
import { CLASS_LOOK, type WealthClass } from '~/utils/asset-class'

/** Quem ainda não tem carteira: o convite, o que cabe nela e a saída para o mercado. */
const props = defineProps<{ headingLevel: 'h1' | 'h2' }>()

const FITS: { assetClass: WealthClass, examples: string }[] = [
  { assetClass: 'fixed_income', examples: 'CDB, LCI, LCA, LIG e Tesouro' },
  { assetClass: 'stock', examples: 'Empresas da B3' },
  { assetClass: 'fii', examples: 'Fundos imobiliários' },
  { assetClass: 'fund', examples: 'Os do seu banco' },
  { assetClass: 'etf', examples: 'Fundos que seguem um índice' },
  { assetClass: 'bdr', examples: 'Empresas de fora' },
]
</script>

<template>
  <div class="grid gap-8 md:gap-11">
    <!-- Sempre petróleo, nos dois temas: as cores da marca não mudam. -->
    <section class="flex flex-col gap-3 rounded-panel bg-brand px-[1.375rem] pt-7 pb-7 text-brand-paper [--ic-focus:var(--ic-sun)] md:flex-row-reverse md:items-center md:justify-between md:gap-10 md:py-11 md:pr-14 md:pl-12">
      <AppOwl class="size-[5.5rem] shrink-0 text-sun md:size-[13.75rem]" />
      <div>
        <component
          :is="props.headingLevel"
          class="max-w-[15em] [text-wrap:wrap] text-[2rem] leading-[1.08] font-extrabold tracking-[-0.015em] md:text-[2.75rem]"
        >
          Veja tudo o que você investiu em um lugar só
        </component>
        <p class="ic-lead mt-3.5 max-w-[32em]">
          Bolsa, renda fixa e fundos. Envie os arquivos da B3 e do seu banco, e a conta aparece aqui.
        </p>
        <div class="mt-[1.625rem] flex flex-wrap gap-2">
          <UButton
            to="/carteira/importar"
            icon="i-ph-upload-simple-bold"
            label="Enviar arquivos"
            class="bg-sun text-on-sun hover:bg-sun/90 active:bg-sun/90"
          />
          <UButton
            to="/carteira/lancar"
            color="neutral"
            variant="outline"
            label="Lançar à mão"
            class="bg-brand-paper/12 text-brand-paper hover:bg-brand-paper/20 active:bg-brand-paper/20"
          />
        </div>
      </div>
    </section>

    <section>
      <h2 class="ic-h2">
        O que cabe na sua carteira
      </h2>
      <ul class="mt-3.5 grid grid-cols-2 gap-2 md:grid-cols-3 wide:grid-cols-6">
        <li
          v-for="{ assetClass, examples } in FITS"
          :key="assetClass"
          class="flex min-h-[6.5rem] flex-col justify-between gap-2 rounded-panel p-3.5 md:min-h-[8.25rem] md:p-4"
          :class="CLASS_LOOK[assetClass].fill"
        >
          <b class="text-xl leading-[1.2] font-bold">{{ CLASS_LOOK[assetClass].plural }}</b>
          <span class="text-sm leading-[1.3]">{{ examples }}</span>
        </li>
      </ul>
      <p class="mt-3.5 text-toned">
        Prefere só olhar?
        <NuxtLink
          to="/descobrir"
          class="ic-link"
        >Ver o mercado</NuxtLink>
      </p>
    </section>
  </div>
</template>
