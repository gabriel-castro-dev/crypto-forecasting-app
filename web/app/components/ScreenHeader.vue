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
  back?: { label: string, to: string }
  /** Nome curto do topo. O título inteiro fica embaixo. */
  barTitle?: string
  /** Início: no celular o Perfil não está na barra de baixo, e a entrada é um botão aqui. */
  profile?: boolean
  /** Sem carteira ou com a tela em erro não há aviso para mostrar. */
  bell?: boolean
  /**
   * Botão de busca. Sem escolha, some em tela interna no celular, onde o título precisa do espaço.
   * `false` em tela que já tem o próprio campo.
   */
  search?: boolean
}>(), { bell: true, search: undefined, profile: false, portfolio: false, back: undefined, barTitle: undefined })
</script>

<template>
  <div :class="props.portfolio ? 'mb-6 md:mb-7' : 'mb-3 md:mb-[1.375rem]'">
    <div class="flex min-h-12 flex-wrap items-center gap-x-2.5 gap-y-3">
      <div class="mr-auto flex min-w-0 flex-1 items-center gap-3.5">
        <UButton
          v-if="props.back"
          :to="props.back.to"
          color="neutral"
          variant="outline"
          size="xl"
          icon="i-ph-arrow-left-bold"
          class="shrink-0"
          square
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
          :class="props.portfolio ? 'sr-only' : 'ic-h1'"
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
      <AssetSearchDialog
        v-if="props.search !== false"
        :class="props.back && !props.search ? 'max-md:hidden' : ''"
      />
      <NotificationsBell v-if="props.bell" />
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
