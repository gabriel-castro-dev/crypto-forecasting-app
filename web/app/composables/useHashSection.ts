/**
 * Leva até a seção do endereço (`#noticias`) quando ela aparece. O roteador só procura a seção na
 * troca de página, antes de a API responder. Se a pessoa já rolou a tela, nada se move.
 */
export function useHashSection(section: Readonly<Ref<HTMLElement | null>>) {
  const route = useRoute()
  watch(section, (element) => {
    if (!element || route.hash !== `#${element.id}` || window.scrollY > 0) return
    element.scrollIntoView()
    element.focus({ preventScroll: true })
  }, { flush: 'post' })
}
