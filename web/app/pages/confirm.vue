<script setup lang="ts">
/** Callback dos links de e-mail: decide o destino pela sessão + tipo do link. */
definePageMeta({ layout: 'auth' })
useHead({ title: 'Confirmando' })

const session = useSupabaseSession()
const authHash = useState<{ type: string | null, error: string | null }>('cf-auth-hash')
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
    void finish('/login?reason=confirm-failed')
    return
  }
  timer = setTimeout(() => void finish('/login?reason=confirm-failed'), TIMEOUT_MS)
  watch(session, (s) => {
    if (!s) return
    if (authHash.value?.type === 'recovery') void finish('/reset-password')
    else void finish('/', AUTH_COPY.emailConfirmed)
  }, { immediate: true })
})

onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div>
    <h1 class="sr-only">
      Confirmando seu e-mail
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
      Confirmando…
    </p>
  </div>
</template>
