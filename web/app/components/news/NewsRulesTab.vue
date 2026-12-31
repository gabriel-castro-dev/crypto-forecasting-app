<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { NewsContext } from '~/composables/useMarketNews'

/** Assunto Regras e impostos: as mudanças aprovadas, que abrem sem a API, e o que saiu nos jornais. */
const props = defineProps<{ context: NewsContext }>()

const hasChanges = ruleChanges.length > 0
const news = useTopicNews(['tax'])
</script>

<template>
  <div class="grid gap-8 md:gap-11">
    <section class="max-w-[53.75rem] big:max-w-none">
      <h2 class="ic-h2">
        Regras e impostos
      </h2>
      <template v-if="hasChanges">
        <p class="mt-1 mb-1.5 text-pretty text-toned">
          O que mudou para quem investe, com a fonte oficial de cada mudança.
        </p>
        <NewsRules :context="props.context" />
      </template>
      <p
        v-else
        class="mt-1 text-pretty text-toned"
      >
        Nenhuma mudança publicada. Quando uma regra ou imposto mudar para quem investe, o aviso aparece aqui, com a fonte oficial.
      </p>
    </section>
    <NewsTopicList
      title="Nos jornais"
      by="subject"
      :news="news"
      :context="props.context"
    />
  </div>
</template>
