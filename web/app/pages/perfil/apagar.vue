<script setup lang="ts">
import { messageOf } from '~/utils/api-errors'
import { countOf } from '~/utils/import-files'
import { UNCHANGED_KEY } from '~/utils/unchanged'

/** Apagar conta: o que some, a chance de baixar antes e a confirmação digitada. */
useHead({ title: 'Apagar conta' })

const api = useApi()
const account = useApiData('account', () => api.get('/api/v1/account'))
const { exporting, exportError, exportData, deleteAccount } = useAccountActions()
const { signOut } = useAuthActions()

const typed = ref('')
const confirmed = computed(() => typed.value.trim() === 'APAGAR')
const deleting = ref(false)
const deleteError = ref<string | null>(null)

/** Sem a contagem (falha ou ainda carregando), a frase continua verdadeira. */
const what = computed(() => {
  const found = account.data.value
  if (!found) return 'Vamos apagar sua carteira, suas ordens e suas preferências.'
  const parts = [
    ...(found.assets_count ? [`sua carteira com ${countOf(found.assets_count, 'ativo', 'ativos')}`] : ['sua carteira']),
    ...(found.fixed_income_count ? [countOf(found.fixed_income_count, 'papel de renda fixa', 'papéis de renda fixa')] : []),
    ...(found.fund_movements_count ? [countOf(found.fund_movements_count, 'movimento de fundos', 'movimentos de fundos')] : []),
    ...(found.orders_count ? [countOf(found.orders_count, 'ordem', 'ordens')] : []),
  ]
  return `Vamos apagar ${parts.join(', ')} e suas preferências.`
})

async function remove() {
  deleting.value = true
  deleteError.value = null
  try {
    await deleteAccount()
  } catch (error) {
    deleteError.value = messageOf(error)
    deleting.value = false
    return
  }
  localStorage.removeItem(UNCHANGED_KEY)
  await signOut('deleted')
}
</script>

<template>
  <div>
    <ScreenHeader
      title="Apagar conta"
      :back="{ label: 'Perfil', to: '/perfil' }"
    />

    <div class="grid max-w-[35rem] big:max-w-[44rem] gap-5">
      <AppNotice
        v-if="deleteError || exportError"
        kind="error"
        :title="deleteError ? 'Não conseguimos apagar sua conta' : 'Não conseguimos baixar seus dados'"
        :description="deleteError ?? exportError ?? undefined"
      />
      <p>{{ what }} <b>Não dá para desfazer.</b></p>
      <UButton
        class="justify-self-start"
        color="neutral"
        variant="outline"
        icon="i-ph-download-simple-bold"
        :loading="exporting"
        :label="exporting ? 'Baixando…' : 'Baixar meus dados antes'"
        @click="exportData"
      />
      <!-- Fora de um <form>: Enter neste campo não pode apagar a conta. -->
      <UFormField label="Digite APAGAR para confirmar">
        <UInput
          v-model="typed"
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          :disabled="deleting"
          class="w-full"
        />
      </UFormField>
      <div class="flex flex-wrap gap-3 max-md:*:flex-auto max-md:*:px-3">
        <UButton
          color="error"
          variant="outline"
          :disabled="!confirmed"
          :loading="deleting"
          :label="deleting ? 'Apagando…' : 'Apagar minha conta'"
          @click="remove"
        />
        <UButton
          to="/perfil"
          :disabled="deleting"
          label="Manter conta"
        />
      </div>
    </div>
  </div>
</template>
