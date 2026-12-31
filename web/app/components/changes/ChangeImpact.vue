<script setup lang="ts">
import { assetPath } from '~/utils/assets'

/** "Pode afetar sua carteira", no detalhe de um aviso: os ativos da pessoa e o que não sabemos. */
const props = defineProps<{ symbols: readonly string[], papers: readonly string[], note?: string }>()

/** `KNCR11, HGLG11 e BOVA11`, com os separadores à parte para cada código ser um link; título de renda fixa não tem página. */
const parts = computed(() => new Intl.ListFormat('pt-BR').formatToParts([...props.symbols, ...props.papers]))
</script>

<template>
  <section class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 ic-block p-4">
    <UIcon
      name="i-ph-wallet-bold"
      class="size-[1.375rem]"
      aria-hidden="true"
    />
    <div>
      <h2 class="ic-h3">
        Pode afetar sua carteira
      </h2>
      <p class="mt-1 text-toned">
        Você tem <template
          v-for="(part, i) in parts"
          :key="i"
        >
          <NuxtLink
            v-if="part.type === 'element' && props.symbols.includes(part.value)"
            :to="assetPath('b3', part.value)"
            class="ic-link"
            translate="no"
          >{{ part.value }}</NuxtLink><span v-else>{{ part.value }}</span>
        </template>.{{ props.note ? ` ${props.note}` : '' }}
      </p>
    </div>
  </section>
</template>
