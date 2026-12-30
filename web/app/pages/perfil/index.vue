<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { Market } from '~/types/api'
import { MARKET_OPTIONS } from '~/utils/assets'
import { CHANGES_NAV } from '~/utils/nav'
import type { ThemePreference } from '~/composables/useTheme'

/** Perfil: o nome salva ao sair do campo; tema, mercado e modo avançado, na hora. */
useHead({ title: 'Perfil' })

const { preferences, status, refresh, update, saving, saveFailed } = usePreferences()
const { email } = useAccountIdentity()
const { preference: theme, setTheme } = useTheme()
const { signOut } = useAuthActions()
const { exporting, exportError, exportData } = useAccountActions()

const THEME_OPTIONS: { value: ThemePreference, label: string }[] = [
  { value: 'system', label: 'Do aparelho' },
  { value: 'light', label: 'Claro' },
  { value: 'dark', label: 'Escuro' },
]

const name = ref('')
watch(() => preferences.value?.display_name, (saved) => {
  name.value = saved ?? ''
}, { immediate: true })

const nameSaved = ref(false)
async function saveName() {
  const next = name.value.trim()
  if (!preferences.value || next === (preferences.value.display_name ?? '')) return
  nameSaved.value = false
  nameSaved.value = await update({ display_name: next || null })
}

const leaving = ref(false)
async function leave() {
  leaving.value = true
  await signOut()
}
</script>

<template>
  <div>
    <ScreenHeader title="Perfil" />

    <div class="max-w-[860px]">
      <AppNotice
        v-if="saveFailed"
        class="mb-7"
        kind="error"
        title="Não conseguimos salvar sua mudança"
        description="Voltamos ao que estava salvo. Tente de novo em alguns segundos."
      />

      <!-- No desktop, a entrada é o item da barra lateral. -->
      <div
        v-if="ruleChanges.length"
        class="ic-panel mb-7 md:hidden"
      >
        <InfoRow
          :to="CHANGES_NAV.to"
          :icon="CHANGES_NAV.icon"
          title="Mudanças nas regras"
          arrow
        >
          Impostos e regras para quem investe
        </InfoRow>
      </div>

      <ProfileSection title="Seus dados">
        <UFormField
          label="Nome"
          :help="nameSaved ? 'Salvo.' : 'Como você quer ser chamado. Salva ao sair do campo.'"
        >
          <UInput
            v-model="name"
            autocomplete="name"
            :maxlength="120"
            :disabled="!preferences"
            class="w-full"
            @blur="saveName"
            @keydown.enter="saveName"
          />
        </UFormField>
        <UFormField
          label="E-mail"
          help="Usado para entrar. Não pode ser alterado aqui."
        >
          <UInput
            :model-value="email"
            readonly
            class="w-full"
            :ui="{ base: 'bg-surface-2 text-toned ring-line' }"
          />
        </UFormField>
        <div>
          <UButton
            to="/reset-password"
            color="neutral"
            variant="outline"
            label="Trocar senha"
          />
        </div>
      </ProfileSection>

      <ProfileSection title="Aparência">
        <div class="grid gap-1.5">
          <p class="text-[0.9375rem] font-semibold">
            Tema
          </p>
          <SegmentedControl
            :model-value="theme"
            :options="THEME_OPTIONS"
            label="Tema"
            block
            @update:model-value="setTheme"
          />
        </div>

        <template v-if="preferences">
          <div class="grid gap-1.5">
            <p class="text-[0.9375rem] font-semibold">
              Mercado que abre primeiro
            </p>
            <SegmentedControl
              :model-value="(preferences.default_market ?? 'b3') as Market"
              :options="MARKET_OPTIONS"
              label="Mercado que abre primeiro"
              block
              @update:model-value="update({ default_market: $event })"
            />
          </div>
          <SettingRow
            title="Modo avançado"
            title-id="modo-avancado"
            description="Mostra indicadores técnicos na página de cada ativo."
          >
            <USwitch
              :model-value="preferences.advanced_mode ?? false"
              size="xl"
              aria-labelledby="modo-avancado"
              @update:model-value="update({ advanced_mode: $event })"
            />
          </SettingRow>
        </template>
        <ErrorState
          v-else-if="status === 'error'"
          title="Não conseguimos carregar suas preferências"
          description="Elas estão salvas. O servidor não respondeu."
          @retry="refresh()"
        />
        <div
          v-else
          role="status"
          class="grid gap-3"
        >
          <span class="sr-only">Carregando suas preferências…</span>
          <USkeleton class="h-4 w-48" />
          <USkeleton class="h-11 w-full" />
        </div>
      </ProfileSection>

      <ProfileSection title="Sua conta">
        <SettingRow
          title="Exportar meus dados"
          description="Carteira, ordens e preferências em um arquivo."
        >
          <UButton
            color="neutral"
            variant="outline"
            icon="i-ph-download-simple-bold"
            :loading="exporting"
            :label="exporting ? 'Baixando…' : 'Baixar arquivo'"
            @click="exportData"
          />
        </SettingRow>
        <AppNotice
          v-if="exportError"
          kind="error"
          title="Não conseguimos baixar seus dados"
          :description="exportError"
        />
        <SettingRow
          title="Apagar conta"
          description="Remove tudo, sem volta. Exporte antes se quiser guardar."
        >
          <UButton
            to="/perfil/apagar"
            color="error"
            variant="outline"
            label="Apagar conta"
          />
        </SettingRow>
        <div>
          <UButton
            variant="ghost"
            icon="i-ph-sign-out-bold"
            class="-ml-2.5"
            :loading="leaving"
            :label="leaving ? 'Saindo…' : 'Sair'"
            @click="leave"
          />
        </div>
      </ProfileSection>

      <p
        class="sr-only"
        role="status"
      >
        {{ saving ? 'Salvando…' : '' }}
      </p>
    </div>
  </div>
</template>
