// Nomes curtos para os tipos GERADOS de notícias (pnpm api:types).
import type { components } from './openapi'

type Schemas = components['schemas']

export type NewsItem = Schemas['NewsItemOut']
export type NewsPage = Schemas['NewsPageOut']
export type Move = Schemas['MoveOut']
export type NewsHighlights = Schemas['NewsHighlightsOut']
export type NewsTopic = Schemas['NewsTopic']
export type LabelEffect = Schemas['LabelEffectOut']
export type MarketSession = Schemas['MarketSessionOut']
export type SessionNumbers = Schemas['SessionNumbersOut']
export type MarketPayout = Schemas['MarketPayoutOut']
