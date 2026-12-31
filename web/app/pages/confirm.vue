<script setup lang="ts">
/** Volta dos links de e-mail e do Google: decide o destino pela sessão e pelo tipo do link. */
definePageMeta({ layout: 'auth' })
useHead({ title: 'Entrando' })

const session = useSupabaseSession()
const authHash = useState<AuthHash>('cf-auth-hash')
const redirect = useSupabaseCookieRedirect()
const toast = useToast()

const TIMEOUT_MS = 8000
let timer: ReturnType<typeof setTimeout> | undefined
let done = false

async function finish(target: string, toastTitle?: string) {
  if (done) return
  done = true
  clearTimeout(timer)
  if (toastTitle) toast.add({ title: toastTitle, color: 'neutral', icon: 'i-ph-check-bold' })
  await navigateTo(target, { replace: true })
}

onMounted(() => {
  if (authHash.value?.error) {
    void finish(`/login?reason=${confirmFailure(authHash.value)}`)
    return
  }
  timer = setTimeout(() => void finish('/login?reason=confirm-failed'), TIMEOUT_MS)
  watch(session, (s) => {
    if (!s) return
    if (authHash.value?.type === 'recovery') void finish('/reset-password')
    else if (authHash.value?.type) void finish('/', AUTH_COPY.emailConfirmed)
    // Sem tipo, veio do Google: volta para onde a pessoa estava.
    else void finish(safeReturnPath(redirect.pluck()))
  }, { immediate: true })
})

onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div>
    <h1 class="sr-only">
      Entrando na sua conta
    </h1>
    <p
      class="flex items-center gap-2 text-toned"
      role="status"
    >
      <UIcon
        name="i-ph-circle-notch-bold"
        class="size-5 animate-spin"
        aria-hidden="true"
      />
      Entrando…
    </p>
  </div>
</template>
