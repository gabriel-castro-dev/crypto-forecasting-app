import { useLocalStorage } from '@vueuse/core'

/** "Ocultar valores": vale em todas as telas e fica salvo no aparelho (Design.md, seção 6). */
export function useHiddenValues() {
  const hidden = useLocalStorage<boolean>('ic:hide-values', false)
  return {
    hidden,
    toggle: () => {
      hidden.value = !hidden.value
    },
  }
}
