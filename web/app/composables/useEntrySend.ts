/** Grava um lançamento fora da bolsa: envio com chave, aviso na Carteira e volta para ela. */
export function useEntrySend<Body extends object>(post: (body: Body & { idempotency_key: string }, portfolioId: string) => Promise<unknown>) {
  const { ensure } = useRealPortfolio()
  const portfolioChanged = usePortfolioChanged()
  const toast = useToast()
  const { sending, unsure, refusal, confirm, retry } = useSafeSend(async (body: Body & { idempotency_key: string }) => {
    await post(body, await ensure())
    // Algumas rotas respondem sem corpo: `true` diz que gravou.
    return true
  })
  let done = ''

  async function finish(saved: Promise<boolean | null>) {
    if (!await saved) return
    await portfolioChanged()
    toast.add({ title: done, duration: 6000 })
    await navigateTo('/carteira')
  }

  return {
    sending,
    unsure,
    refusal,
    send: (body: Body, message: string) => {
      done = message
      return finish(confirm(body))
    },
    retry: () => finish(retry()),
  }
}
