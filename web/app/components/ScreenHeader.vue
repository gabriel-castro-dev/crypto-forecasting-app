<script setup lang="ts">
import { PROFILE_NAV } from '~/utils/nav'

/**
 * Topo de toda tela com menu: título à esquerda; ações da tela, busca e avisos à direita.
 * Botões da tela vão em `actions`. O slot padrão é para controle largo (escolha de mercado): no
 * celular ele desce para a linha de baixo.
 */
const props = withDefaults(defineProps<{
  /** Vai no `h1`, sempre. */
  title: string
  /** Início e Carteira: mostra o nome da carteira, e o `h1` fica só para leitor de tela. */
  portfolio?: boolean
  /** O `h1` fica só para leitor de tela, porque a tela já abre com ele escrito. */
  hideTitle?: boolean
  back?: { label: string, to: string }
  /** Nome curto do topo. O título inteiro fica embaixo. */
  barTitle?: string
  /** Início: no celular o Perfil não está na barra de baixo, e a entrada é um botão aqui. */
  profile?: boolean
}>(), { profile: false, portfolio: false, hideTitle: false, back: undefined, barTitle: undefined })
</script>

<template>
  <div class="mb-6 md:mb-7">
    <div class="flex min-h-12 flex-wrap items-center gap-x-2.5 gap-y-3">
      <div class="mr-auto flex min-w-0 flex-1 items-center gap-1">
        <UButton
          v-if="props.back"
          :to="props.back.to"
          color="neutral"
          variant="ghost"
          icon="i-ph-arrow-left-bold"
          class="-ml-2.5 text-default"
          :square="!props.hideTitle"
          :label="props.hideTitle ? props.back.label : undefined"
          :aria-label="`Voltar para ${props.back.label}`"
        />
        <PortfolioSwitcher v-if="props.portfolio" />
        <span
          v-if="props.barTitle"
          class="ic-h1 truncate"
        >{{ props.barTitle }}</span>
        <h1
          v-else
          tabindex="-1"
          class="outline-none"
          :class="props.hideTitle || props.portfolio ? 'sr-only' : 'ic-h1'"
        >
          {{ props.title }}
        </h1>
      </div>
      <div
        v-if="$slots.default"
        class="max-md:order-last max-md:w-full"
      >
        <slot />
      </div>
      <slot name="actions" />
      <!-- Em tela interna do celular o título precisa do espaço; a busca está em toda tela do menu. -->
      <AssetSearchDialog :class="props.back ? 'max-md:hidden' : ''" />
      <NotificationsBell />
      <UButton
        v-if="props.profile"
        class="md:hidden"
        :to="PROFILE_NAV.to"
        color="neutral"
        variant="outline"
        size="xl"
        :icon="PROFILE_NAV.icon"
        :aria-label="PROFILE_NAV.label"
      />
    </div>
    <h1
      v-if="props.barTitle"
      tabindex="-1"
      class="ic-h1 mt-5 outline-none"
    >
      {{ props.title }}
    </h1>
  </div>
</template>
