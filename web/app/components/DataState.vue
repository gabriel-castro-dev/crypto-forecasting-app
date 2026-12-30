<script setup lang="ts" generic="T">
import type { ApiData } from '~/composables/useApiData'
import { describeError, messageOf } from '~/utils/api-errors'

/**
 * Mostra o estado certo de um `useApiData`: esqueleto, conteúdo, erro, indisponível ou inexistente.
 * Cada bloco da tela tem o seu, para a falha de um não derrubar o outro.
 */
const props = defineProps<{
  source: ApiData<T>
  /** Lido enquanto carrega: "Carregando sua carteira…" */
  loadingLabel: string
  /** "Não conseguimos carregar sua carteira" */
  errorTitle: string
  /** "Proventos ainda não estão disponíveis" */
  unavailableTitle: string
  /** O erro é da tela inteira, não de um bloco dela. */
  page?: boolean
}>()

defineSlots<{
  default: (props: { data: T }) => unknown
  /** Formato final da tela, em `USkeleton`. */
  skeleton?: () => unknown
  /** 404 ou resposta vazia por não existir. */
  missing?: () => unknown
  /** 503: no lugar do aviso padrão, quando a tela tem algo útil a oferecer. */
  unavailable?: () => unknown
}>()

const { data, phase, dimmed, updating, error } = props.source

// Resposta rápida não pisca esqueleto.
const slow = ref(false)
watch(phase, (now, _before, onCleanup) => {
  slow.value = false
  if (now !== 'loading') return
  const timer = setTimeout(() => {
    slow.value = true
  }, 300)
  onCleanup(() => clearTimeout(timer))
}, { immediate: true })
</script>

<template>
  <div :aria-busy="phase === 'loading' || updating">
    <div
      v-if="phase === 'loading'"
      :class="slow ? '' : 'invisible'"
    >
      <p
        class="sr-only"
        role="status"
      >
        {{ slow ? props.loadingLabel : '' }}
      </p>
      <div aria-hidden="true">
        <slot name="skeleton">
          <div class="grid gap-3 py-2">
            <USkeleton class="h-4 w-1/3" />
            <USkeleton class="h-4 w-2/3" />
            <USkeleton class="h-4 w-1/2" />
          </div>
        </slot>
      </div>
    </div>

    <div
      v-else-if="phase === 'ready'"
      class="transition-opacity duration-160"
      :class="dimmed ? 'opacity-60' : ''"
    >
      <slot :data="data as T" />
    </div>

    <slot
      v-else-if="phase === 'unavailable'"
      name="unavailable"
    >
      <EmptyState
        icon="i-ph-hourglass-bold"
        :title="props.unavailableTitle"
        description="Estamos preparando esta parte."
      />
    </slot>

    <slot
      v-else-if="phase === 'missing'"
      name="missing"
    >
      <EmptyState title="Não encontramos estes dados" />
    </slot>

    <ErrorState
      v-else
      :title="props.errorTitle"
      :page="props.page"
      :description="`Seus dados estão salvos. ${messageOf(error)}`"
      :detail="describeError(error)"
      @retry="props.source.refresh()"
    />
  </div>
</template>
