// Aliases legíveis sobre os tipos GERADOS em openapi.d.ts (pnpm api:types). Nunca editar api.d.ts à mão.
import type { components } from './openapi'

export type Kline = components['schemas']['KlineOut']
export type FeatureRow = components['schemas']['FeatureRowOut']
export type Ticker24h = components['schemas']['Ticker24hOut']
export type SymbolRow = components['schemas']['SymbolOut']
export type Health = components['schemas']['HealthOut']
export type Timeframe = components['schemas']['Timeframe']
export type DailyReading = components['schemas']['DailyReadingOut']
export type ForecastPoint = components['schemas']['ForecastOut']
export type ForecastMetrics = components['schemas']['ForecastMetricsOut']
export type MonteCarloSeriesOut = components['schemas']['MonteCarloSeriesOut']
export type PreferencesIn = components['schemas']['PreferencesIn']
export type PreferencesOut = components['schemas']['PreferencesOut']
export type NotificationChannel = NonNullable<PreferencesIn['notifications']>['channel']

/** Chaves numéricas (indicadores) de uma linha de features — todas nullable (warm-up). */
export type FeatureKey = Exclude<keyof FeatureRow, 'symbol' | 'timestamp'>

export type Market = components['schemas']['Market']
export type Asset = components['schemas']['AssetOut']
export type AssetClass = components['schemas']['AssetClass']
export type AssetDetail = components['schemas']['AssetDetailOut']
export type AssetList = components['schemas']['AssetList']
export type AssetListItem = components['schemas']['AssetListItemOut']
export type VolatilityLevel = components['schemas']['VolatilityLevel']
export type DailyBar = components['schemas']['DailyBarOut']
export type AssetIndicators = components['schemas']['AssetIndicatorsOut']
export type IndicatorPoint = components['schemas']['IndicatorPointOut']
export type AssetForecast = components['schemas']['AssetForecastOut']
export type Signal = components['schemas']['SignalOut']
export type Scorecard = components['schemas']['ScorecardOut']
export type EndedForecast = components['schemas']['EndedForecastOut']
export type Position = components['schemas']['PositionOut']
export type AssetEvent = components['schemas']['AssetEventOut']
export type AssetEvents = components['schemas']['AssetEventsOut']
