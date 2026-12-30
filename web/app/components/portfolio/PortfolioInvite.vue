<script setup lang="ts">
/** Quem ainda não tem carteira: o convite, o que vai aparecer aqui e a saída para o mercado. */
const props = defineProps<{ headingLevel: 'h1' | 'h2' }>()
</script>

<template>
  <div class="grid gap-7 md:gap-9">
    <!-- Sempre petróleo, nos dois temas: as cores da marca não mudam. -->
    <section class="grid items-center gap-6 rounded-[20px] bg-brand p-6 text-brand-paper [--ic-focus:var(--ic-sun)] md:grid-cols-[1fr_auto] md:p-9">
      <div>
        <component
          :is="props.headingLevel"
          class="ic-h1"
        >
          Veja todos os seus investimentos da B3 em um lugar
        </component>
        <p class="mt-2.5 mb-5.5 max-w-[52ch] opacity-80">
          Baixe um arquivo na Área do Investidor da B3 e envie aqui. Leva cerca de 3 minutos e o arquivo não fica guardado.
        </p>
        <div class="flex flex-wrap gap-3">
          <UButton
            to="/carteira/importar"
            icon="i-ph-upload-simple-bold"
            label="Importar da B3"
            class="bg-brand-amber text-brand hover:bg-brand-amber/90 active:bg-brand-amber/90"
          />
          <UButton
            to="/carteira/lancar"
            color="neutral"
            variant="outline"
            label="Lançar à mão"
            class="bg-transparent text-brand-paper ring-brand-paper/60 hover:bg-brand-paper/10 active:bg-brand-paper/10"
          />
        </div>
      </div>
      <AppBrand
        symbol
        on-brand
        class="hidden w-[168px] md:block"
        aria-hidden="true"
      />
    </section>

    <section class="max-w-[720px]">
      <h2 class="ic-h2 mb-3">
        O que você vai ver aqui
      </h2>
      <div class="ic-panel">
        <InfoRow
          icon="i-ph-wallet-bold"
          title="Quanto você tem"
        >
          O total de hoje e quanto mudou no último pregão.
        </InfoRow>
        <InfoRow
          icon="i-ph-scales-bold"
          title="Se está rendendo bem"
        >
          Seu resultado ao lado do CDI e do Ibovespa.
        </InfoRow>
        <InfoRow
          icon="i-ph-coins-bold"
          title="O que vai receber"
        >
          Dividendos, JCP e rendimentos de FII, com data e valor.
        </InfoRow>
      </div>
      <p class="mt-4">
        Prefere só olhar?
        <NuxtLink
          to="/descobrir"
          class="ic-link"
        >Olhar o mercado</NuxtLink>
      </p>
    </section>
  </div>
</template>
