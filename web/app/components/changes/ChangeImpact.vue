<script setup lang="ts">
import { assetPath } from '~/utils/assets'

/** "Pode afetar sua carteira", no detalhe de um aviso: os ativos da pessoa e o que não sabemos. */
const props = defineProps<{ symbols: readonly string[], note?: string }>()

/** `KNCR11, HGLG11 e BOVA11`, com os separadores à parte para cada código ser um link. */
const parts = computed(() => new Intl.ListFormat('pt-BR').formatToParts(props.symbols))
</script>

<template>
  <section class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 rounded-panel border border-line bg-selected p-4">
    <UIcon
      name="i-lucide-wallet"
      class="mt-0.5 size-5"
      aria-hidden="true"
    />
    <div>
      <h2 class="text-base font-semibold tracking-normal">
        Pode afetar sua carteira
      </h2>
      <p class="mt-1 text-[0.9375rem] text-toned">
        Você tem <template
          v-for="(part, i) in parts"
          :key="i"
        >
          <NuxtLink
            v-if="part.type === 'element'"
            :to="assetPath('b3', part.value)"
            class="ic-link"
            translate="no"
          >{{ part.value }}</NuxtLink><template v-else>{{ part.value }}</template>
        </template>.{{ props.note ? ` ${props.note}` : '' }}
      </p>
    </div>
  </section>
</template>
