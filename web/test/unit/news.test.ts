import { describe, expect, it } from 'vitest'
import type { Move, NewsItem } from '../../app/types/news'
import { moveSentence, newsDate, newsLinkLabel, noNewsSentence, otherNews, safeUrl } from '../../app/utils/news'

const NOW = new Date('2026-12-30T12:00:00Z')
const item = (over: Partial<NewsItem> = {}): NewsItem => ({
  id: 1, kind: 'news', title: 'Manchete de exemplo', source_name: 'Jornal Exemplo', url: 'https://exemplo.com/1', published_at: '2026-12-28T22:10:00Z', time_known: true, ...over,
})
const move = (over: Partial<Move> = {}): Move => ({
  session_date: '2026-12-29', return_pct: -2.14, benchmark: 'IBOV', benchmark_return_pct: 0.58, is_latest_session: true, items: [], ...over,
})

describe('notícias', () => {
  it('data em Brasília, sem hora quando a fonte só informa o dia', () => {
    expect(newsDate(item(), NOW)).toBe('28/12, 19:10')
    expect(newsDate(item({ published_at: '2026-12-28T03:00:00Z', time_known: false }), NOW)).toBe('28/12')
    expect(newsDate(item({ published_at: '2025-12-28T03:00:00Z', time_known: false }), NOW)).toBe('28/12/2025')
  })
  it('só https vira link', () => {
    expect(safeUrl('https://exemplo.com/a?b=1')).toBe('https://exemplo.com/a?b=1')
    for (const url of ['http://exemplo.com', 'javascript:alert(1)', ' https://exemplo.com', '//exemplo.com', '/ativo', 'data:text/html,x', '']) expect(safeUrl(url)).toBeNull()
  })
  it('o leitor de tela sabe que abre em outra aba', () => {
    expect(newsLinkLabel(item(), NOW)).toBe('Manchete de exemplo, Jornal Exemplo, 28/12, 19:10, abre em outra aba')
    expect(newsLinkLabel(item({ kind: 'filing', title: 'Fato relevante', source_name: 'B3' }), NOW)).toBe('Fato relevante, documento oficial, B3, 28/12, 19:10, abre em outra aba')
  })
  it('tira os já mostrados e os repetidos entre páginas', () => {
    expect(otherNews([item(), item({ id: 2 }), item({ id: 3 }), item({ id: 2 })], [item()]).map(i => i.id)).toEqual([2, 3])
  })
  it('sem notícia, diz quais fontes foram olhadas', () => {
    expect(noNewsSentence(['B3', 'InfoMoney', 'Valor'])).toBe('Nenhuma notícia encontrada nas fontes que acompanhamos: B3, InfoMoney e Valor.')
    expect(noNewsSentence([])).toBe('Nenhuma notícia encontrada nas fontes que acompanhamos.')
  })
})

describe('por que mexeu', () => {
  it('conta o fato e compara, sem dizer causa', () => {
    expect(moveSentence(move(), 'PETR4', NOW)).toBe('PETR4 caiu 2,14% em 29/12. No mesmo dia, o Ibovespa subiu 0,58%.')
    expect(moveSentence(move({ benchmark: 'BTC', return_pct: 9, benchmark_return_pct: -0.001 }), 'ETH', NOW)).toBe('ETH subiu 9,00% em 29/12. No mesmo dia, o Bitcoin ficou estável.')
  })
  it('no próprio Bitcoin, ou sem o índice do dia, não compara', () => {
    expect(moveSentence(move({ benchmark: null, benchmark_return_pct: null }), 'BTC', NOW)).toBe('BTC caiu 2,14% em 29/12.')
    expect(moveSentence(move({ benchmark_return_pct: null }), 'PETR4', NOW)).toBe('PETR4 caiu 2,14% em 29/12.')
  })
})
