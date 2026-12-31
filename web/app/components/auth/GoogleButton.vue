<script setup lang="ts">
/** Entrar ou criar conta pelo Google: é a mesma ação. O desenho segue as regras de marca do Google. */
const emit = defineEmits<{ failed: [message: string] }>()

const { continueWithGoogle } = useAuthActions()
const leaving = ref(false)

async function go() {
  leaving.value = true
  const result = await continueWithGoogle()
  // Deu certo: o navegador já está saindo para o Google, e o botão continua ocupado.
  if (result.ok) return
  leaving.value = false
  emit('failed', result.message ?? AUTH_COPY.googleFailed)
}

// Voltar do Google pela seta do navegador pode trazer a página como estava, com o botão ocupado.
useEventListener('pageshow', () => {
  leaving.value = false
})
</script>

<template>
  <div class="grid gap-[1.125rem]">
    <button
      type="button"
      class="flex min-h-12 w-full items-center justify-center gap-3 rounded-control border border-[#747775] bg-white px-4 text-base font-semibold text-[#1f1f1f] hover:bg-[#f2f2f2] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-progress"
      :disabled="leaving"
      :aria-busy="leaving"
      @click="go"
    >
      <img
        src="/brand/google.svg"
        alt=""
        class="size-5"
      >
      {{ leaving ? 'Abrindo o Google…' : 'Continuar com o Google' }}
    </button>
    <p class="flex items-center gap-3 text-sm text-toned before:h-px before:flex-1 before:bg-(--ui-border) after:h-px after:flex-1 after:bg-(--ui-border)">
      ou com e-mail
    </p>
  </div>
</template>
