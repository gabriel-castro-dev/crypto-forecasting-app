/**
 * A tela já existe no site? Botão que leva a uma tela de outra fase usa isto e aparece sozinho
 * quando a rota entra, sem mudar o componente.
 */
export function useRouteExists(path: string): boolean {
  // O que sobra cai na página "não encontramos".
  return useRouter().resolve(path).matched.some(record => !record.path.includes(':slug'))
}
