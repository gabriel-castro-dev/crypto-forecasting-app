<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import { messageOf } from '~/utils/api-errors'

/** Nome da carteira aberta no topo do Início e da Carteira; o menu troca de carteira, muda o nome e cria outra. */
const { create, rename, open: openPortfolio } = useRealPortfolio()
const portfolios = usePortfolioList()
const current = computed(() => portfolios.data.value?.current ?? null)

/** O mesmo formulário dá nome à carteira nova e muda o da que está aberta. */
const naming = ref<'new' | 'rename'>('new')
const asking = ref(false)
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
  const actions: DropdownMenuItem[] = [
    { label: 'Renomear', icon: 'i-ph-pencil-simple-bold', onSelect: () => ask('rename') },
    { label: 'Nova carteira', icon: 'i-ph-plus-bold', onSelect: () => ask('new') },
  ]
  return [others, actions].filter(group => group.length)
})

function ask(what: typeof naming.value) {
  naming.value = what
  name.value = what === 'rename' ? current.value?.name ?? '' : ''
  problem.value = null
  asking.value = true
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
    if (naming.value === 'new') {
      // A página recarrega: o botão continua girando até lá.
      openPortfolio(await create(wanted))
      return
    }
    if (current.value && wanted !== current.value.name) await rename(current.value.id, wanted)
    asking.value = false
  } catch (error) {
    problem.value = messageOf(error)
  }
  saving.value = false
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
        class="size-[1.125rem] shrink-0"
        aria-hidden="true"
      />
      <span class="sr-only">, trocar ou renomear a carteira</span>
    </button>
  </UDropdownMenu>
  <span
    v-else-if="portfolios.phase.value === 'ready'"
    class="ic-h1"
    translate="no"
  >Investclaro</span>
  <UModal
    v-model:open="asking"
    :title="naming === 'new' ? 'Nova carteira' : 'Renomear carteira'"
    :description="naming === 'new' ? 'Cada carteira tem os próprios papéis e o próprio total.' : 'Só o nome muda. Seus papéis continuam iguais.'"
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
          :label="naming === 'new' ? (saving ? 'Criando…' : 'Criar carteira') : (saving ? 'Salvando…' : 'Salvar nome')"
        />
      </form>
    </template>
  </UModal>
</template>
