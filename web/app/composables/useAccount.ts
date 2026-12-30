interface SessionUser { id: string, email?: string }

/**
 * `sub` da pessoa logada, ou `null`. Vem da sessão, que existe antes de `useSupabaseUser`
 * terminar de ler o token. O tipo do módulo esconde `user` por causa do uso em servidor;
 * aqui é só navegador, e nada de acesso é decidido por este valor.
 */
export function useAccount() {
  const session = useSupabaseSession()
  const user = computed(() => (session.value as { user?: SessionUser } | null)?.user ?? null)
  return {
    id: computed(() => user.value?.id ?? null),
    email: computed(() => user.value?.email ?? null),
  }
}
