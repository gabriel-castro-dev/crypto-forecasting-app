/** Assuntos da tela Notícias, cada um com endereço próprio (Design.md, "Notícias"). */
export type NewsTab = 'tudo' | 'carteira' | 'dividendos' | 'economia' | 'analistas' | 'regras'

const TABS: readonly { key: NewsTab, label: string }[] = [
  { key: 'tudo', label: 'Tudo' },
  { key: 'carteira', label: 'Da sua carteira' },
  { key: 'dividendos', label: 'Dividendos' },
  { key: 'economia', label: 'Economia e mundo' },
  { key: 'analistas', label: 'Analistas' },
  { key: 'regras', label: 'Regras e impostos' },
]

export function newsTopicRoute(tab: NewsTab): { path: string, query: Record<string, string> } {
  return { path: '/noticias', query: tab === 'tudo' ? {} : { assunto: tab } }
}

/** Assunto do endereço; desconhecido abre "Tudo". */
export function newsTabOf(value: unknown): NewsTab {
  return TABS.find(tab => tab.key === value)?.key ?? 'tudo'
}

/** Itens de `<LinkTabs>`. */
export function newsTabs(current: NewsTab) {
  return TABS.map(tab => ({ label: tab.label, to: newsTopicRoute(tab.key), active: tab.key === current }))
}
