<script setup lang="ts">
import { createReusableTemplate, useMediaQuery } from '@vueuse/core'

/** "Adicionar": menu no computador, folha no celular, com as mesmas duas opções. */
const open = ref(false)
const isMobile = useMediaQuery('(max-width: 767px)')
const [DefineOptions, AddOptions] = createReusableTemplate()
</script>

<template>
  <div>
    <DefineOptions>
      <InfoRow
        icon="i-lucide-plus"
        title="Lançar compra ou venda"
        to="/carteira/lancar"
      >
        Uma operação por vez, à mão.
      </InfoRow>
      <InfoRow
        icon="i-lucide-file-spreadsheet"
        title="Atualizar pelo arquivo da B3"
        to="/carteira/importar"
      >
        Várias de uma vez, sem repetir as que já estão aqui.
      </InfoRow>
    </DefineOptions>

    <UDrawer
      v-if="isMobile"
      v-model:open="open"
      title="Adicionar"
      description="Escolha como atualizar sua carteira."
      :ui="{ description: 'sr-only', body: '-mx-4', container: 'pb-6' }"
    >
      <UButton
        color="neutral"
        variant="outline"
        icon="i-lucide-plus"
        label="Adicionar"
      />
      <template #body>
        <AddOptions />
      </template>
    </UDrawer>
    <UPopover
      v-else
      v-model:open="open"
      :content="{ align: 'end' }"
      :ui="{ content: 'w-[380px]' }"
    >
      <UButton
        color="neutral"
        variant="outline"
        icon="i-lucide-plus"
        label="Adicionar"
      />
      <template #content>
        <AddOptions />
      </template>
    </UPopover>
  </div>
</template>
