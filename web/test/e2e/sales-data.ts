import type { SalesMonth, SalesTax } from '../../app/types/portfolio'
import { day } from './portfolio-data'

/** Vendas dos mockups `vendas` e `vendas-acima`, sempre no mês de hoje e nos anteriores. */
type Group = SalesMonth['groups'][number]

const today = day(0)
/** `AAAA-MM`, contado do mês atual. */
export const monthKey = (offset: number) => new Date(Date.UTC(Number(today.slice(0, 4)), Number(today.slice(5, 7)) - 1 + offset, 1)).toISOString().slice(0, 7)
const YEAR = Number(today.slice(0, 4))

function month(offset: number, over: Partial<SalesMonth>, common: Partial<Group> = {}, fii: Partial<Group> = {}): SalesMonth {
  const group = (name: Group['group'], values: Partial<Group>): Group => ({ group: name, sales: 0, sales_count: 0, calculated_count: 0, result: null, losses_used: 0, gain_after_losses: 0, loss_balance: 0, ...values })
  return {
    month: monthKey(offset), is_closed: offset < 0, stock_sales: 0, stock_sales_count: 0, stock_calculated_count: 0, stock_result: null, is_within_limit: true, gain_within_limit: 0,
    payment_deadline: null, not_calculated: [], warnings: [], is_complete: true, ...over, groups: [group('common', { loss_balance: 186, ...common }), group('fii', { loss_balance: 92, ...fii })],
  }
}
const inLimit = (offset: number, sold: number, count: number, result: number) => month(offset,
  { stock_sales: sold, stock_sales_count: count, stock_calculated_count: count, stock_result: result, gain_within_limit: result },
  { sales: sold, sales_count: count, calculated_count: count })

const now = inLimit(0, 4210, 3, 312.4)
const july = month(-2, {}, {}, { sales: 3166, sales_count: 1, calculated_count: 1, result: -92 })

const base: SalesTax = {
  as_of: today, year: YEAR, first_transaction_date: '2021-03-15', stock_sales_limit: 20000,
  months: [july, inLimit(-1, 1706, 1, 51), now], years_with_sales: [YEAR], reminder: null, warnings: [], is_complete: true,
}
export const quietSales = base

const sale = (symbol: string, date: string, amount: number, reason: SalesMonth['not_calculated'][number]['reason']) => ({ symbol, trade_date: `${monthKey(-1)}-${date}`, amount, reason })
export const reminder = { month: monthKey(-1), deadline: today, groups: ['common' as const], has_gain_above_limit: true }
export const salesAbove: SalesTax = {
  ...base,
  months: [july, month(-1, {
    stock_sales: 24300, stock_sales_count: 5, stock_calculated_count: 3, stock_result: 2000, is_within_limit: false, payment_deadline: today, is_complete: false, warnings: ['etf_type_unknown'],
    not_calculated: [sale('MGLU3', '12', 1274, 'unknown_cost'), sale('PETR4', '18', 3412, 'possible_day_trade'), sale('TAEE11', '19', 900, 'unit'), sale('ELET3', '20', 500, 'unknown_asset')],
  }, { sales: 25000, sales_count: 7, calculated_count: 4, result: 2140, losses_used: 186, gain_after_losses: 1954, loss_balance: 0 }), now],
  reminder, is_complete: false,
}
