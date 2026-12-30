import type { components } from './openapi'

export type Order = components['schemas']['OrderOut']
export type OrderDetail = components['schemas']['OrderDetailOut']
export type OrderState = components['schemas']['OrderState']
export type OrderPreviewIn = components['schemas']['OrderPreviewIn']
export type OrderPreview = components['schemas']['OrderPreviewOut']
export type OrderIn = components['schemas']['OrderIn']
export type Executor = components['schemas']['ExecutorName']
export type Side = components['schemas']['Side']
export type OrderType = components['schemas']['OrderType']
export type Simulation = components['schemas']['SimulationOut']
