import { useLocalStorage } from '@vueuse/core'

/**
 * Lista do que a pessoa já viu ou resolveu, só neste aparelho e só para ela. A chave precisa estar
 * no plugin `account-guard`, que a apaga ao sair.
 */
export function useDeviceList(key: string) {
  const { id: accountId } = useAccount()
  const saved = useLocalStorage(key, { sub: '', items: [] as string[] })
  const items = computed(() => (accountId.value && saved.value.sub === accountId.value ? saved.value.items : []))
  return {
    items,
    add: (item: string) => {
      if (!items.value.includes(item)) saved.value = { sub: accountId.value ?? '', items: [...items.value, item] }
    },
  }
}
