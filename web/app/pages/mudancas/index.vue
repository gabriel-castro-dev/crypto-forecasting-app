<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import { sortRuleChanges } from '~/utils/rule-changes'

/** Mudanças: o que mudou para quem investe? Tudo vem do próprio site, então abre com a API fora do ar. */
useHead({ title: 'Mudanças nas regras' })

const changes = sortRuleChanges(ruleChanges)
</script>

<template>
  <div>
    <ScreenHeader title="Mudanças nas regras" />

    <div
      v-if="changes.length"
      class="grid max-w-[760px] gap-7 md:gap-9"
    >
      <p class="max-w-[60ch] text-toned">
        Impostos e regras que mudaram para quem investe, com a fonte oficial de cada uma.
      </p>
      <div class="ic-panel">
        <ChangesChangeRow
          v-for="change in changes"
          :key="change.id"
          :change="change"
        />
      </div>
    </div>
    <EmptyState
      v-else
      icon="i-lucide-landmark"
      title="Nenhuma mudança publicada"
      description="Quando uma regra ou imposto mudar para quem investe, o aviso aparece aqui, com a fonte oficial."
      :actions="[{ label: 'Ir para o Início', to: '/', color: 'neutral', variant: 'outline' }]"
    />
  </div>
</template>
