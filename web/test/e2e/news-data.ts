import type { FakeApi } from './fixtures'

/** Manchetes, jornais e endereços inventados, como nos mockups `ativo-noticias`. */
const row = (id: number, kind: 'news' | 'filing', title: string, source_name: string, published_at: string, over = {}) => ({
  id, kind, filing_type: kind === 'filing' ? 'material_fact' : null, title, source_name, published_at, time_known: true, url: `https://exemplo.com/${id}`, ...over,
})
export const moveItems = [
  row(1, 'filing', 'Fato relevante', 'B3', '2026-12-28T22:10:00Z'),
  row(2, 'news', 'Manchete de exemplo: empresa divulga a produção do trimestre', 'Jornal Exemplo', '2026-12-29T14:05:00Z'),
  row(3, 'news', 'Manchete de exemplo: preço do minério recua no exterior', 'Portal Exemplo', '2026-12-29T12:30:00Z'),
]
const others = [
  row(4, 'filing', 'Comunicado ao mercado', 'CVM', '2026-12-22T03:00:00Z', { filing_type: 'notice', time_known: false }),
  row(5, 'news', 'Manchete de exemplo: <b>conselho</b> aprova plano para o próximo ano', 'Jornal Exemplo', '2026-12-18T23:15:00Z'),
  row(6, 'news', 'Manchete de exemplo: setor fecha acordo', 'Portal Exemplo', '2026-12-16T13:20:00Z', { url: 'http://exemplo.com/6' }),
  ...Array.from({ length: 14 }, (_, i) => row(7 + i, 'news', `Manchete antiga ${i + 1}`, 'Jornal Exemplo', '2026-12-10T12:00:00Z')),
]
export const move = { session_date: '2026-12-29', return_pct: 1.12, benchmark: 'IBOV', benchmark_return_pct: -1.58, is_latest_session: true, items: moveItems }
export const newsPage = { items: [...moveItems, ...others], updated_at: '2026-12-30T10:40:00Z', sources: ['B3', 'InfoMoney', 'Valor', 'Agência Brasil'], next_before: '1765368000-20' }

/** Liga as notícias de um ativo; `asked` guarda o `before` de cada página pedida. */
export function withNews(api: FakeApi, asset: string, asked: (string | null)[] = []) {
  api.answers[`GET /assets/${asset}/moves`] = [move]
  api.answers[`GET /assets/${asset}/news`] = (_route: unknown, url: URL) => {
    asked.push(url.searchParams.get('before'))
    return url.searchParams.has('before')
      ? { ...newsPage, items: [row(90, 'news', 'Manchete da segunda página', 'Jornal Exemplo', '2026-12-01T12:00:00Z')], next_before: null }
      : newsPage
  }
}
