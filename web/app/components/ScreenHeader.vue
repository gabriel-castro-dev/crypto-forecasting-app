<script setup lang="ts">
/**
 * Cabeçalho de toda tela com menu. No celular vira a barra do topo: logo e busca, ou voltar e
 * título em tela interna. Ações da tela vão no slot padrão.
 */
const props = withDefaults(defineProps<{
  title: string
  /** O título existe para leitor de tela, mas a tela abre com a resposta (Início). */
  hideTitle?: boolean
  back?: { label: string, to: string }
  /** Nome curto na barra do celular. O título inteiro fica embaixo dela, em toda largura. */
  barTitle?: string
  /** Busca no topo do desktop. No celular o ícone está sempre lá. */
  search?: boolean
}>(), { hideTitle: false, back: undefined, barTitle: undefined, search: false })
</script>

<template>
  <div>
    <div class="sticky top-0 z-20 -mx-4 -mt-5 mb-5 flex min-h-14 items-center gap-1 border-b border-line bg-default pr-2 pl-4 md:hidden">
      <template v-if="props.back">
        <UButton
          :to="props.back.to"
          color="neutral"
          variant="ghost"
          icon="i-lucide-arrow-left"
          class="-ml-3"
          :aria-label="`Voltar para ${props.back.label}`"
        />
        <span class="mr-auto truncate text-[1.0625rem] font-semibold">{{ props.barTitle ?? props.title }}</span>
      </template>
      <NuxtLink
        v-else
        to="/"
        class="mr-auto rounded-option"
        aria-label="Investclaro, início"
      >
        <AppBrand class="h-[30px]" />
      </NuxtLink>
      <AssetSearchDialog />
    </div>

    <div
      class="mb-5 flex-wrap items-center gap-4 md:mb-7 md:flex"
      :class="(props.back && !props.barTitle) || props.hideTitle ? 'max-md:sr-only' : 'flex'"
    >
      <NuxtLink
        v-if="props.back"
        :to="props.back.to"
        class="hidden min-h-11 items-center gap-1.5 rounded-option text-[0.9375rem] text-toned hover:text-default md:inline-flex"
      >
        <UIcon
          name="i-lucide-arrow-left"
          class="size-4"
          aria-hidden="true"
        />
        {{ props.back.label }}
      </NuxtLink>
      <h1
        tabindex="-1"
        class="mr-auto outline-none"
        :class="props.hideTitle ? 'sr-only' : props.barTitle ? 'ic-h1 w-full text-balance' : props.back ? 'text-[1.375rem] leading-tight' : 'ic-h1'"
      >
        {{ props.title }}
      </h1>
      <slot />
      <AssetSearch
        v-if="props.search"
        shortcut
        class="hidden w-[300px] md:inline-flex"
        :class="props.hideTitle ? 'ml-auto' : ''"
      />
    </div>
  </div>
</template>
