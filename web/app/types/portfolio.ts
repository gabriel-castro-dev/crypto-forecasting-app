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
export type MissingSplit = Schemas['MissingSplitOut']
export type Unrecognized = Schemas['UnrecognizedOut']
export type ImportPreview = Schemas['ImportPreviewOut']
export type ImportPaperLine = Schemas['ImportPaperLineOut']
export type ImportLine = Schemas['ImportLineOut']
export type ImportResult = Schemas['ImportResultOut']
export type Resolution = Schemas['ResolutionIn']
export type Transaction = Schemas['TransactionOut']
export type TransactionIn = Schemas['TransactionIn']
export type SalesTax = Schemas['SalesTaxOut']
export type SalesMonth = Schemas['SalesMonthOut']
export type SalesGroup = Schemas['SalesGroupOut']
export type SalesReminder = Schemas['SalesReminderOut']
export type SaleLeftOut = Schemas['SaleNotCalculatedOut']
export type Wealth = Schemas['WealthOut']
export type FixedIncome = Schemas['FixedIncomeOut']
export type Paper = Schemas['PaperOut']
export type PaperTerms = Schemas['PaperTermsIn']
export type PaperMovement = Schemas['PaperMovementOut']
export type Indexer = Schemas['Indexer']
export type PaperKind = Schemas['PaperKind']
export type Funds = Schemas['PortfolioFundsOut']
export type Fund = Schemas['FundOut']
export type FundOption = Schemas['FundOptionOut']
export type FundChoice = Schemas['FundChoiceIn']
export type ImportFund = Schemas['ImportFundOut']
export type ReportType = NonNullable<Schemas['ImportFileOut']['report_type']>
/** A chave nasce no envio (`useSafeSend`). */
export type NewPaper = Omit<Schemas['NewPaperIn'], 'idempotency_key'>
export type NewPaperMovement = Omit<Schemas['NewPaperMovementIn'], 'idempotency_key'>
export type NewFundMovement = Omit<Schemas['NewFundMovementIn'], 'idempotency_key'>
