import type { FormErrorEvent } from '@nuxt/ui'

/**
 * Formulário com `:validate-on="[]"`: confere ao enviar, e o erro some assim que a pessoa volta a
 * digitar no campo. Conferir ao sair do campo faria a frase sumir no meio do toque em "Enviar":
 * o botão sobe e o toque se perde.
 */

/** `@error` do UForm: o foco vai para o primeiro campo errado. */
export function focusFirstError(event: FormErrorEvent): void {
  const id = event.errors[0]?.id
  // Os campos ficam bloqueados até o UForm terminar o envio.
  if (id) setTimeout(() => document.getElementById(id)?.focus())
}

/** `@input` do UForm. */
export function clearFieldError(form: { clear: (name?: string) => void } | null, event: Event): void {
  const { name } = event.target as HTMLInputElement
  if (name) form?.clear(name)
}
