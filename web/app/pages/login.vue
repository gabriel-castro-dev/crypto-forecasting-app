<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useHead({ title: 'Entrar' })

const route = useRoute()
const { signIn } = useAuthActions()
const redirect = useSupabaseCookieRedirect()

const schema = z.object({
  email: z.email('Informe um e-mail válido.'),
  password: z.string().min(1, 'Informe a senha.'),
})
type Schema = z.output<typeof schema>

const state = reactive<Schema>({ email: '', password: '' })
const form = useTemplateRef('form')
const submitting = ref(false)
const error = ref<string | null>(null)
const hint = ref<string | null>(null)

const notice = computed(() => {
  if (route.query.reason === 'expired') return AUTH_COPY.sessionExpired
  if (route.query.reason === 'confirm-failed') return AUTH_COPY.linkExpired
  if (route.query.reason === 'google-failed') return AUTH_COPY.googleFailed
  if (route.query.reason === 'deleted') return AUTH_COPY.accountDeleted
  return null
})

function onGoogleFailed(message: string) {
  error.value = message
  hint.value = null
}

async function onSubmit(event: FormSubmitEvent<Schema>) {
  error.value = null
  hint.value = null
  submitting.value = true
  try {
    const result = await signIn(event.data.email, event.data.password)
    if (!result.ok) {
      error.value = result.message ?? AUTH_COPY.invalidCredentials
      hint.value = result.hint ?? null
      return
    }
    // Volta para onde a pessoa estava.
    await navigateTo(safeReturnPath(redirect.pluck()))
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div>
    <h1 class="text-[1.875rem] leading-[1.2] font-extrabold md:text-4xl">
      Entrar
    </h1>

    <AppNotice
      v-if="notice && !error"
      class="mt-4"
      :kind="route.query.reason === 'deleted' ? 'done' : 'next'"
      :icon="route.query.reason === 'deleted' ? undefined : 'i-ph-clock-bold'"
      :title="notice"
    />

    <AuthGoogleButton
      class="mt-[1.125rem]"
      @failed="onGoogleFailed"
    />

    <UForm
      ref="form"
      :schema="schema"
      :state="state"
      class="mt-[1.125rem] grid gap-[1.125rem]"
      novalidate
      :validate-on="[]"
      @input="clearFieldError(form, $event)"
      @submit="onSubmit"
      @error="focusFirstError"
    >
      <AuthAlert
        :message="error"
        :hint="hint"
      />

      <UFormField
        name="email"
        label="E-mail"
      >
        <UInput
          v-model="state.email"
          type="email"
          autocomplete="email"
          spellcheck="false"
          autocapitalize="none"
          placeholder="voce@exemplo.com"
          class="w-full"
        />
      </UFormField>

      <UFormField
        name="password"
        label="Senha"
      >
        <AuthPasswordField v-model="state.password" />
      </UFormField>

      <UButton
        type="submit"
        block
        size="xl"
        :loading="submitting"
        :aria-busy="submitting"
        :label="submitting ? 'Entrando…' : 'Entrar'"
      />
    </UForm>

    <p class="mt-3">
      <NuxtLink
        to="/forgot-password"
        class="ic-link inline-flex min-h-11 items-center"
      >Esqueci a senha</NuxtLink>
    </p>
    <p>
      Não tem conta?
      <NuxtLink
        to="/signup"
        class="ic-link inline-flex min-h-11 items-center"
      >Criar conta</NuxtLink>
    </p>
  </div>
</template>
