<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useHead({ title: 'Criar conta' })

const { signUp } = useAuthActions()
const pendingEmail = usePendingEmail()

const schema = z.object({
  email: z.email('Informe um e-mail válido.'),
  password: z.string().min(8, 'A senha precisa ter pelo menos 8 caracteres.'),
})
type Schema = z.output<typeof schema>

const state = reactive<Schema>({ email: '', password: '' })
const form = useTemplateRef('form')
const submitting = ref(false)
const error = ref<string | null>(null)
const hint = ref<string | null>(null)

function onGoogleFailed(message: string) {
  error.value = message
  hint.value = null
}

async function onSubmit(event: FormSubmitEvent<Schema>) {
  error.value = null
  hint.value = null
  submitting.value = true
  try {
    const result = await signUp(event.data.email, event.data.password)
    if (!result.ok) {
      error.value = result.message ?? AUTH_COPY.signupFailed
      hint.value = result.hint ?? null
      return
    }
    // A tela seguinte é a mesma, exista ou não a conta.
    pendingEmail.value = event.data.email
    await navigateTo('/confirm-email')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div>
    <h1 class="text-[1.875rem] leading-[1.2] font-extrabold md:text-4xl">
      Criar conta
    </h1>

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
        help="Enviamos um link para confirmar."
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
        help="Pelo menos 8 caracteres."
      >
        <AuthPasswordField
          v-model="state.password"
          autocomplete="new-password"
        />
      </UFormField>

      <UButton
        type="submit"
        block
        size="xl"
        :loading="submitting"
        :aria-busy="submitting"
        :label="submitting ? 'Criando conta…' : 'Criar conta'"
      />
    </UForm>

    <p class="mt-3">
      Já tem conta?
      <NuxtLink
        to="/login"
        class="ic-link inline-flex min-h-11 items-center"
      >Entrar</NuxtLink>
    </p>
  </div>
</template>
