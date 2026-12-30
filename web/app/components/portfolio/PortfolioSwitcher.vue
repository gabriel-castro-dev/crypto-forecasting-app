<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import { messageOf } from '~/utils/api-errors'

/** Nome da carteira aberta no topo do Início e da Carteira; o menu troca de carteira e cria outra. */
const { create, open: openPortfolio } = useRealPortfolio()
const portfolios = usePortfolioList()
const current = computed(() => portfolios.data.value?.current ?? null)

const creating = ref(false)
const name = ref('')
const saving = ref(false)
const problem = ref<string | null>(null)

const items = computed<DropdownMenuItem[][]>(() => {
  const list = portfolios.data.value?.list ?? []
  const others: DropdownMenuItem[] = list.length > 1
    ? list.map(portfolio => ({
        label: portfolio.name,
        type: 'checkbox',
        checked: portfolio.id === current.value?.id,
        onSelect: () => openPortfolio(portfolio.id),
      }))
    : []
  return [others, [{ label: 'Nova carteira', icon: 'i-ph-plus-bold', onSelect: startCreating }]].filter(group => group.length) as DropdownMenuItem[][]
})

function startCreating() {
  name.value = ''
  problem.value = null
  creating.value = true
}

async function save() {
  const wanted = name.value.trim()
  if (!wanted) {
    problem.value = 'Dê um nome para a carteira.'
    return
  }
  saving.value = true
  problem.value = null
  try {
    openPortfolio(await create(wanted))
  } catch (error) {
    problem.value = messageOf(error)
    saving.value = false
  }
}
</script>

<template>
  <!-- Sem carteira ainda, a tela mostra o convite: não há o que trocar. -->
  <UDropdownMenu
    v-if="current"
    :items="items"
    :content="{ align: 'start' }"
  >
    <button
      type="button"
      class="ic-h1 flex min-h-12 max-w-full items-center gap-2 rounded-control"
    >
      <span class="truncate">{{ current.name }}</span>
      <UIcon
        name="i-ph-caret-down-bold"
        class="size-[18px] shrink-0"
        aria-hidden="true"
      />
      <span class="sr-only">, trocar de carteira</span>
    </button>
  </UDropdownMenu>
  <span
    v-else-if="portfolios.phase.value === 'ready'"
    class="ic-h1"
    translate="no"
  >Investclaro</span>
  <UModal
    v-model:open="creating"
    title="Nova carteira"
    description="Cada carteira tem os próprios papéis e o próprio total."
  >
    <template #body>
      <form
        class="grid gap-5"
        novalidate
        @submit.prevent="save"
      >
        <UFormField
          label="Nome"
          :error="problem ?? undefined"
        >
          <UInput
            v-model="name"
            autofocus
            maxlength="60"
            placeholder="Longo prazo"
            class="w-full"
          />
        </UFormField>
        <UButton
          type="submit"
          class="justify-self-start"
          :loading="saving"
          :label="saving ? 'Criando…' : 'Criar carteira'"
        />
      </form>
    </template>
  </UModal>
</template>
