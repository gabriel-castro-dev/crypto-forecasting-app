/** Ao trocar de tela, o foco vai para o h1, para o leitor de tela anunciar onde a pessoa está. */
export default defineNuxtPlugin((nuxtApp) => {
  const router = useRouter()
  let changedPage = false

  router.afterEach((to, from) => {
    changedPage = from.matched.length > 0 && to.path !== from.path
  })
  nuxtApp.hook('page:finish', () => {
    if (!changedPage) return
    changedPage = false
    requestAnimationFrame(() => {
      document.querySelector<HTMLElement>('main h1')?.focus({ preventScroll: true })
    })
  })
})
