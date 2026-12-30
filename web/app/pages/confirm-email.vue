<script setup lang="ts">
definePageMeta({ layout: 'auth', middleware: 'guest' })
useHead({ title: 'Confirme seu e-mail' })

const pendingEmail = usePendingEmail()
const { resendConfirmation } = useAuthActions()

// Acesso direto, sem cadastro em andamento.
if (!pendingEmail.value) await navigateTo('/signup')

const { remaining, start } = useCooldown()
onMounted(start)

const sending = ref(false)
const resent = ref<string | null>(null)

async function resend() {
  sending.value = true
  try {
    resent.value = (await resendConfirmation(pendingEmail.value)).message ?? AUTH_COPY.resendSent
    start()
  } finally {
    sending.value = false
  }
}

const buttonLabel = computed(() => {
  if (sending.value) return 'Enviando…'
  return remaining.value > 0 ? `Reenviar em ${remaining.value} s` : 'Reenviar'
})
</script>

<template>
  <div class="grid gap-[1.125rem]">
    <h1 class="text-[1.875rem] leading-[1.2] font-extrabold md:text-4xl">
      Confirme seu e-mail
    </h1>
    <p class="text-toned">
      Se este e-mail for novo, enviamos um link para <b class="break-words text-default">{{ pendingEmail }}</b>. Ele vale por 24 horas.
      Não chegou? Confira o spam.
    </p>
    <AppNotice
      v-if="resent"
      kind="done"
      :title="resent"
    />
    <UButton
      color="neutral"
      variant="outline"
      block
      size="xl"
      :disabled="remaining > 0"
      :loading="sending"
      :label="buttonLabel"
      @click="resend"
    />
    <NuxtLink
      to="/login"
      class="ic-link inline-flex min-h-11 items-center justify-self-start"
    >Voltar para entrar</NuxtLink>
  </div>
</template>
