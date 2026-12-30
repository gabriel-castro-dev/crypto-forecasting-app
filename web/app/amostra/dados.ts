import type { GroupedColumn, RowGroup } from '~/utils/grouped-table'
import type { MonthBar } from '~/utils/bars'
import type { Notice } from '~/utils/notifications'
import type { WealthClass } from '~/utils/asset-class'

/** Os números do desenho aprovado (docs/design/mockups/v5/final), todos inventados. */
export interface SampleRow {
  key: string
  title: string
  detail: string
  invested: number
  value: number
  result: number | null
  day?: number
  weight: number
}

const row = (title: string, detail: string, invested: number, value: number, weight: number, day?: number, rate = true): SampleRow =>
  ({ key: `${title}:${detail}`, title, detail, invested, value, result: rate ? value - invested : null, day, weight })

export const GROUPS: RowGroup<SampleRow>[] = [
  { assetClass: 'fixed_income', value: 33376.87, result: 3776.87, weight: 38.6, rows: [
    row('CDB', 'Banco Serrano, vence 14/06/2027', 11000, 13486.2, 15.6),
    row('LCI', 'Banco Litoral, vence 22/01/2027', 8000, 8641.77, 10),
    row('Tesouro IPCA+ 2035', 'Tesouro Nacional, vence 15/05/2035', 5600, 6248.9, 7.2),
    row('LIG', 'Banco Serrano, vence 10/03/2028', 5000, 5000, 5.8, undefined, false),
  ] },
  { assetClass: 'stock', value: 17644, result: 3112, weight: 20.4, rows: [
    row('ITUB4', 'Itaú Unibanco, 200 × 38,42', 4980, 7684, 8.9, 1.92),
    row('WEGE3', 'WEG, 120 × 44,15', 4344, 5298, 6.1, -0.62),
    row('PETR4', 'Petrobras, 150 × 31,08', 5208, 4662, 5.4, -1.14),
  ] },
  { assetClass: 'fii', value: 11769.8, result: 102.3, weight: 13.6, rows: [
    row('KNCR11', 'Kinea Rendimentos, 60 × 104,30', 5994, 6258, 7.2, 0.06),
    row('HGLG11', 'Pátria Log, 35 × 157,48', 5673.5, 5511.8, 6.4, -0.28),
  ] },
  { assetClass: 'fund', value: 11746.83, result: 546.83, weight: 13.6, rows: [
    row('Litoral Crédito Privado', '3.812,407 cotas × 1,7483 em 29/12', 6000, 6665.27, 7.7),
    row('Serra Azul Multimercado', '2.105,118 cotas × 2,4139 em 28/12', 5200, 5081.56, 5.9),
  ] },
  { assetClass: 'etf', value: 8978.24, result: 1705.84, weight: 10.4, rows: [
    row('IVVB11', 'S&P 500 em reais, 14 × 418,60', 4636.8, 5860.4, 6.8, 0.48),
    row('BOVA11', 'Ibovespa, 22 × 141,72', 2635.6, 3117.84, 3.6, 0.21),
  ] },
  { assetClass: 'bdr', value: 2854.4, result: 638.4, weight: 3.3, rows: [
    row('AAPL34', 'Apple, 40 × 71,36', 2216, 2854.4, 3.3, 0.91),
  ] },
]

export const COLUMNS: GroupedColumn<SampleRow>[] = [
  { key: 'invested', label: 'Você aplicou', widths: [118, 104, 84], optional: true },
  { key: 'value', label: 'Vale hoje', widths: [128, 108, 88] },
  { key: 'result', label: 'Resultado', widths: [128, 112, 94] },
  { key: 'day', label: '29/12', widths: [84, 76, 66], empty: row => row.day === undefined },
  { key: 'weight', label: 'Peso', widths: [70, 62, 54] },
]

const EARNED = [1146, -217, 1322, 778, 1646, -761, 1819, -32, 1242, 1787, -276, 1750]
const TOTALS = [62700, 63900, 66600, 67200, 71700, 72400, 75600, 75400, 79000, 82200, 83300, 86400]
export const MONTHS: MonthBar[] = EARNED.map((value, i) => ({ month: `2026-${String(i + 1).padStart(2, '0')}`, value, total: TOTALS[i] }))
export const NEW_PORTFOLIO: MonthBar[] = [null, null, 2, 5, 6, 8, 11, 24, 41, 38, -22, 221]
  .map((value, i) => ({ month: `2026-${String(i + 1).padStart(2, '0')}`, value, total: value === null ? null : 700 + i * 1100 }))

export const MOVED: { symbol: string, assetClass: WealthClass, value: number, pct: number }[] = [
  { symbol: 'ITUB4', assetClass: 'stock', value: 144.75, pct: 1.92 },
  { symbol: 'IVVB11', assetClass: 'etf', value: 28, pct: 0.48 },
  { symbol: 'AAPL34', assetClass: 'bdr', value: 25.74, pct: 0.91 },
  { symbol: 'HGLG11', assetClass: 'fii', value: -15.48, pct: -0.28 },
  { symbol: 'WEGE3', assetClass: 'stock', value: -33.05, pct: -0.62 },
  { symbol: 'PETR4', assetClass: 'stock', value: -53.76, pct: -1.14 },
]

const notice = (key: string, value: Partial<Notice>): Notice => ({
  key, kind: 'risk_change', importance: 'high', date: '2026-12-29', title: '', detail: [], label: 'Risco', target: { screen: 'orders' }, is_read: true, ...value,
}) as Notice

export const NOTICES: Notice[] = [
  notice('ordem', { kind: 'order_answer', title: 'Você já executou esta ordem?', detail: ['Compra de 20 WEGE3 por até ', { money: 43.8 }, ', preparada em 28/12.'], asset_class: 'stock', label: 'WEGE3', is_read: false }),
  notice('prazo', { kind: 'maturity', title: 'Sua LCI do Banco Litoral vence em 23 dias', detail: ['Cerca de ', { money: 8690 }, ' voltam para a sua conta, sem imposto de renda.'], asset_class: 'fixed_income', event_date: '2027-01-22', target: { screen: 'fixed_income' }, is_read: false }),
  notice('provento', { kind: 'payout_announced', importance: 'medium', title: 'KNCR11 anunciou rendimento', detail: ['Você deve receber ', { money: 63 }, ' em 14/01.'], asset_class: 'fii', label: 'KNCR11', target: { screen: 'payouts' }, is_read: false }),
  notice('regra', { kind: 'rule_change', importance: 'medium', title: 'Regra de imposto muda em 01/01', detail: ['Pode afetar KNCR11 e HGLG11.'], asset_class: 'fii', event_date: '2027-01-01', date: '2026-12-28', target: { screen: 'rule_change', id: 'exemplo' } }),
  notice('jornal', { kind: 'news', importance: 'low', title: 'Petróleo cai com previsão de oferta maior em 2027', source_name: 'Diário do Mercado', asset_class: 'stock', label: 'PETR4', target: { screen: 'external', url: 'https://example.com/petroleo' } }),
  notice('neutro', { importance: 'low', title: 'Sem classe conhecida, o quadradinho fica neutro', detail: ['E mostra uma palavra curta.'] }),
]
