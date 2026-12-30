// Nomes curtos para os tipos GERADOS de carteira e conta (pnpm api:types).
import type { components } from './openapi'

type Schemas = components['schemas']

export type Summary = Schemas['SummaryOut']
export type Position = Schemas['PositionOut']
export type Performance = Schemas['PerformanceOut']
export type PerformancePoint = Schemas['PerformancePointOut']
export type Period = Performance['period']
export type PortfolioIncome = Schemas['PortfolioIncomeOut']
export type Income = Schemas['IncomeOut']
export type PortfolioSignal = Schemas['PortfolioSignalOut']
export type Risk = Schemas['RiskOut']
export type Difference = Schemas['DifferenceOut']
export type Unrecognized = Schemas['UnrecognizedOut']
export type ImportPreview = Schemas['ImportPreviewOut']
export type ImportLine = Schemas['ImportLineOut']
export type ImportResult = Schemas['ImportResultOut']
export type Resolution = Schemas['ResolutionIn']
export type Transaction = Schemas['TransactionOut']
export type TransactionIn = Schemas['TransactionIn']
