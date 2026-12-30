import type { CanvasRenderingTarget2D } from 'fancy-canvas'
import type { IChartApi, IPrimitivePaneView, ISeriesApi, ISeriesPrimitive, SeriesAttachedParameter, SeriesType, Time } from 'lightweight-charts'
import { rootScale } from './scale'

export interface RangeDrawing {
  /** Contorno por ponto, a partir do último fechamento. Vazio: sem faixa. */
  outline: readonly { time: Time, lower: number, upper: number }[]
  last: { time: Time, price: number } | null
  labels: { lower: string, upper: string } | null
  colors: { bandFrom: string, band: string, edge: string, sun: string, halo: string, surface: string, text: string }
}

/**
 * Faixa saindo do último fechamento, linha do dia e o sol no preço atual. Lightweight Charts não
 * preenche entre duas linhas, então isto é um primitivo preso à série de preço.
 */
export class RangePrimitive implements ISeriesPrimitive<Time> {
  private drawing: RangeDrawing | null = null
  private chart: IChartApi | null = null
  private series: ISeriesApi<SeriesType> | null = null
  private requestUpdate?: () => void

  private readonly band: IPrimitivePaneView = {
    zOrder: () => 'bottom',
    renderer: () => ({ draw: target => this.drawBand(target) }),
  }

  private readonly marks: IPrimitivePaneView = {
    zOrder: () => 'top',
    renderer: () => ({ draw: target => this.drawMarks(target) }),
  }

  attached(param: SeriesAttachedParameter<Time>): void {
    this.chart = param.chart as IChartApi
    this.series = param.series
    this.requestUpdate = param.requestUpdate
  }

  detached(): void {
    this.chart = null
    this.series = null
    this.requestUpdate = undefined
  }

  set(drawing: RangeDrawing): void {
    this.drawing = drawing
    this.requestUpdate?.()
  }

  paneViews(): readonly IPrimitivePaneView[] {
    return [this.band, this.marks]
  }

  private at(time: Time, price: number): { x: number, y: number } | null {
    const x = this.chart?.timeScale().timeToCoordinate(time) ?? null
    const y = this.series?.priceToCoordinate(price) ?? null
    return x === null || y === null ? null : { x, y }
  }

  private corners() {
    const outline = this.drawing?.outline ?? []
    const upper = outline.map(point => this.at(point.time, point.upper))
    const lower = outline.map(point => this.at(point.time, point.lower))
    const known = (points: ({ x: number, y: number } | null)[]) => points.filter(point => point !== null)
    return { upper: known(upper), lower: known(lower) }
  }

  private drawBand(target: CanvasRenderingTarget2D): void {
    const { drawing } = this
    const { upper, lower } = this.corners()
    if (!drawing || upper.length < 2 || lower.length < 2) return

    target.useMediaCoordinateSpace(({ context }) => {
      context.save()
      context.beginPath()
      upper.forEach((point, i) => (i ? context.lineTo(point.x, point.y) : context.moveTo(point.x, point.y)))
      for (const point of [...lower].reverse()) context.lineTo(point.x, point.y)
      context.closePath()
      const fade = context.createLinearGradient(upper[0]!.x, 0, upper.at(-1)!.x, 0)
      fade.addColorStop(0, drawing.colors.bandFrom)
      fade.addColorStop(1, drawing.colors.band)
      context.fillStyle = fade
      context.fill()

      context.strokeStyle = drawing.colors.edge
      context.lineWidth = 1.5
      context.lineJoin = 'round'
      for (const edge of [upper, lower]) {
        context.beginPath()
        edge.forEach((point, i) => (i ? context.lineTo(point.x, point.y) : context.moveTo(point.x, point.y)))
        context.stroke()
      }
      context.restore()
    })
  }

  private drawMarks(target: CanvasRenderingTarget2D): void {
    const { drawing } = this
    const last = drawing?.last ? this.at(drawing.last.time, drawing.last.price) : null
    if (!drawing || !last) return
    const { upper, lower } = this.corners()

    const size = rootScale()
    target.useMediaCoordinateSpace(({ context, mediaSize }) => {
      context.save()
      if (upper.length > 1) {
        context.strokeStyle = drawing.colors.edge
        context.lineWidth = 1
        context.beginPath()
        context.moveTo(last.x, 0)
        context.lineTo(last.x, mediaSize.height)
        context.stroke()
        context.beginPath()
        context.arc(last.x, last.y, 16 * size, 0, Math.PI * 2)
        context.fillStyle = drawing.colors.halo
        context.fill()
      }

      context.beginPath()
      context.arc(last.x, last.y, 9 * size, 0, Math.PI * 2)
      context.fillStyle = drawing.colors.sun
      context.fill()
      context.strokeStyle = drawing.colors.surface
      context.lineWidth = 2
      context.stroke()

      const [top, bottom] = [upper.at(-1), lower.at(-1)]
      if (drawing.labels && top && bottom) {
        context.font = `700 ${18 * size}px Gabarito, system-ui, sans-serif`
        context.textAlign = 'right'
        context.fillStyle = drawing.colors.text
        context.fillText(drawing.labels.upper, top.x, top.y - 9 * size)
        context.fillText(drawing.labels.lower, bottom.x, bottom.y + 21 * size)
      }
      context.restore()
    })
  }
}
