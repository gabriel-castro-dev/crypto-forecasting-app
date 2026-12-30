// Aliases legíveis sobre os tipos GERADOS em openapi.d.ts (pnpm api:types). Nunca editar api.d.ts à mão.
import type { components } from './openapi'

export type ForecastPoint = components['schemas']['ForecastOut']
export type PreferencesIn = components['schemas']['PreferencesIn']
export type PreferencesOut = components['schemas']['PreferencesOut']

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
