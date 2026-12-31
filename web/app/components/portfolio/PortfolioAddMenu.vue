<script setup lang="ts">
import { createReusableTemplate, useMediaQuery } from '@vueuse/core'

/** "Adicionar": menu no computador, folha no celular, com as mesmas opções. */
const open = ref(false)
const isMobile = useMediaQuery('(max-width: 767px)')
const [DefineOptions, AddOptions] = createReusableTemplate()

const OPTIONS = [
  { label: 'Enviar arquivos', detail: 'Da B3 e do banco, sem repetir o que já está aqui', icon: 'i-ph-upload-simple-bold', to: '/carteira/importar' },
  { label: 'Lançar compra ou venda', detail: 'Ação, FII, ETF ou BDR', icon: 'i-ph-plus-bold', to: '/carteira/lancar' },
  { label: 'Lançar renda fixa ou fundo', detail: 'CDB, LCI, Tesouro ou fundo do banco', icon: 'i-ph-plus-bold', to: '/carteira/lancar?tipo=renda-fixa' },
] as const
</script>

<template>
  <div>
    <DefineOptions>
      <ul>
        <li
          v-for="option in OPTIONS"
          :key="option.label"
        >
          <NuxtLink
            :to="option.to"
            class="flex min-h-14 items-center gap-3.5 rounded-control px-3 py-2 -outline-offset-3! transition-colors duration-160 hover:bg-surface-2"
          >
            <UIcon
              :name="option.icon"
              class="size-5 shrink-0"
              aria-hidden="true"
            />
            <span>
              <span class="block font-semibold">{{ option.label }}</span>
              <span class="block text-sm text-toned">{{ option.detail }}</span>
            </span>
          </NuxtLink>
        </li>
      </ul>
    </DefineOptions>

    <UDrawer
      v-if="isMobile"
      v-model:open="open"
      title="Adicionar"
      description="Escolha como atualizar sua carteira."
      :ui="{ description: 'sr-only', body: '-mx-3', container: 'pb-6' }"
    >
      <UButton
        size="xl"
        icon="i-ph-plus-bold"
        aria-label="Adicionar"
      />
      <template #body>
        <AddOptions />
      </template>
    </UDrawer>
    <UPopover
      v-else
      v-model:open="open"
      :content="{ align: 'end' }"
      :ui="{ content: 'w-[23.75rem] p-2' }"
    >
      <UButton
        icon="i-ph-plus-bold"
        label="Adicionar"
      />
      <template #content>
        <AddOptions />
      </template>
    </UPopover>
  </div>
</template>
