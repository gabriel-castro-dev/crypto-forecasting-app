<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useHead({ title: 'Esqueci a senha' })

const { forgotPassword } = useAuthActions()

const schema = z.object({ email: z.email('Informe um e-mail válido.') })
type Schema = z.output<typeof schema>
const state = reactive<Schema>({ email: '' })

const form = useTemplateRef('form')
const submitting = ref(false)
const sent = ref(false)
const error = ref<string | null>(null)
const { remaining, start } = useCooldown()

async function onSubmit(event: FormSubmitEvent<Schema>) {
  error.value = null
  submitting.value = true
  try {
    const result = await forgotPassword(event.data.email)
    sent.value = result.ok
    if (result.ok) start()
    else error.value = result.message ?? AUTH_COPY.forgotNetwork
  } finally {
    submitting.value = false
  }
}

const buttonLabel = computed(() => {
  if (submitting.value) return 'Enviando…'
  if (remaining.value > 0) return `Enviar de novo em ${remaining.value} s`
  return sent.value ? 'Enviar de novo' : 'Enviar link'
})
</script>

<template>
  <div>
    <h1 class="text-[1.875rem] leading-[1.2] font-extrabold md:text-4xl">
      Criar uma senha nova
    </h1>
    <p class="mt-[1.125rem] text-toned">
      Informe seu e-mail e enviaremos um link.
    </p>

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
      <AuthAlert :message="error" />
      <AppNotice
        v-if="sent"
        kind="done"
        :title="AUTH_COPY.forgotSent"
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

      <UButton
        type="submit"
        block
        size="xl"
        :loading="submitting"
        :aria-busy="submitting"
        :disabled="remaining > 0"
        :label="buttonLabel"
      />
    </UForm>

    <NuxtLink
      to="/login"
      class="ic-link mt-3 inline-flex min-h-11 items-center"
    >Voltar para entrar</NuxtLink>
  </div>
</template>
