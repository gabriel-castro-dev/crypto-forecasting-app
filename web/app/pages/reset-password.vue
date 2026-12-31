<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'

// Sem middleware guest: a sessão de recuperação é uma sessão válida.
definePageMeta({ layout: 'auth' })
useHead({ title: 'Senha nova' })

const session = useSupabaseSession()
const user = useSupabaseUser()
const authHash = useState<{ type: string | null, error: string | null }>('cf-auth-hash')
const supabase = useSupabaseClient()
const { updatePassword } = useAuthActions()
const toast = useToast()

// Vale para o link do e-mail e para "Trocar senha" no Perfil.
// Pronto quando há sessão (o link de recuperação já foi consumido pelo supabase-js) ou evento PASSWORD_RECOVERY.
const ready = ref(!!session.value)
const linkInvalid = ref(!!authHash.value?.error)
watch(session, (s) => {
  if (s) ready.value = true
}, { immediate: true })
onMounted(() => {
  const { data } = supabase.auth.onAuthStateChange((event) => {
    if (event === 'PASSWORD_RECOVERY') ready.value = true
  })
  onBeforeUnmount(() => data.subscription.unsubscribe())
  // Sem sessão após um instante → link expirado/inválido.
  setTimeout(() => {
    if (!ready.value) linkInvalid.value = true
  }, 4000)
})

const email = computed(() => (user.value?.email as string | undefined) ?? '')

const schema = z.object({
  password: z.string().min(8, 'A senha precisa ter pelo menos 8 caracteres.'),
})
type Schema = z.output<typeof schema>
const state = reactive<Schema>({ password: '' })
const form = useTemplateRef('form')
const submitting = ref(false)
const error = ref<string | null>(null)

async function onSubmit(event: FormSubmitEvent<Schema>) {
  error.value = null
  submitting.value = true
  try {
    const r = await updatePassword(event.data.password)
    if (!r.ok) {
      error.value = r.message ?? AUTH_COPY.passwordUpdateFailed
      return
    }
    toast.add({ title: AUTH_COPY.passwordUpdated, color: 'neutral', icon: 'i-ph-check-bold' })
    await navigateTo('/', { replace: true })
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div>
    <h1 class="text-[1.875rem] leading-[1.2] font-extrabold md:text-4xl">
      Escolha a senha nova
    </h1>

    <div
      v-if="!ready && linkInvalid"
      class="mt-[1.125rem] grid gap-[1.125rem]"
    >
      <AppNotice
        kind="error"
        :title="AUTH_COPY.linkExpired"
      />
      <UButton
        to="/forgot-password"
        block
        size="xl"
        label="Pedir outro link"
      />
    </div>
    <p
      v-else-if="!ready"
      class="mt-[1.125rem] flex items-center gap-2 text-toned"
      role="status"
    >
      <UIcon
        name="i-ph-circle-notch-bold"
        class="size-5 animate-spin"
        aria-hidden="true"
      />
      Conferindo o link…
    </p>

    <UForm
      v-else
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

      <!-- Para o gerenciador de senhas saber de qual conta é. -->
      <input
        :value="email"
        type="email"
        autocomplete="username"
        class="hidden"
        readonly
        tabindex="-1"
        aria-hidden="true"
      >

      <UFormField
        name="password"
        label="Senha nova"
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
        :label="submitting ? 'Salvando…' : 'Salvar e entrar'"
      />
    </UForm>
  </div>
</template>
