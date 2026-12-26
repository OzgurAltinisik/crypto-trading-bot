import { type Chart, dispose, init, type KLineData, type OverlayEvent, registerLocale, registerOverlay } from "klinecharts"
import React from "react"

import { cssVar } from "@/lib/format"
import { lang, locale } from "@/lib/lang"
import { type Bar, BAR, daily, type Order } from "@/lib/practice"
import { t } from "@/lib/text"

const p = t.practice
export type Tool = "horizontalStraightLine" | "segment" | "fibonacciLine"
export type View = "4h" | "1d"
export type ChartHandle = { draw(tool: Tool): void; remove(all: boolean): void; push(b: Bar): void }
type Level = "entry" | "stop" | "target"
const LEVELS: Level[] = ["entry", "stop", "target"]
const COLOR: Record<Level, string> = { entry: "--ink", stop: "--down", target: "--up" }

registerLocale("tr", { time: "", open: "A ", high: "Y ", low: "D ", close: "K ", volume: "Hacim ", change: "", turnover: "", second: "sn", minute: "dk", hour: "s", day: "g", week: "h", month: "ay", year: "y" })
registerLocale("en", { time: "", open: "O ", high: "H ", low: "L ", close: "C ", volume: "Volume ", change: "", turnover: "", second: "s", minute: "min", hour: "h", day: "d", week: "w", month: "mo", year: "y" })

/** Entry, stop and target over the whole width; the stop and the target can be dragged. */
registerOverlay<Level>({
  name: "level",
  totalStep: 2,
  needDefaultYAxisFigure: true,
  createPointFigures: ({ coordinates: [a], bounding, overlay }) => {
    if (!a) return []
    const color = cssVar(COLOR[overlay.extendData])
    return [
      { type: "line", attrs: { coordinates: [{ x: 0, y: a.y }, { x: bounding.width, y: a.y }] }, styles: { style: "dashed", dashedValue: [6, 4], size: 2, color } },
      { type: "text", attrs: { x: bounding.width - 4, y: a.y - 2, text: p.levels[overlay.extendData], align: "right", baseline: "bottom" }, styles: { color, backgroundColor: "transparent", size: 12, family: FONT } },
    ]
  },
})

const MINE = "#3b93f5" // the visitor's own drawings
const FONT = "JetBrains Mono, ui-monospace, monospace"
const kline = (b: Bar): KLineData => ({ timestamp: b.time * 1000, open: b.open, high: b.high, low: b.low, close: b.close, volume: b.volume })

/** Days before or after the question instead of a date, until the trade is over. */
function time(ms: number, at: number, open: boolean, onlyHour: boolean, axis: boolean) {
  const d = new Date(ms)
  const hour = d.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" })
  if (onlyHour) return hour
  const n = Math.floor(ms / 86_400_000) - Math.floor(at / 86_400)
  const date = open ? d.toLocaleDateString(locale, { day: "2-digit", month: "short", year: "2-digit" }) : p.dayShort(n)
  return axis ? date : date + " " + hour
}

/** `bars`: everything to be seen now. New candles come through `push`, the daily view loads again. */
export const PracticeChart = React.forwardRef<ChartHandle, {
  id: string
  at: number
  bars: Bar[]
  view: View
  open: boolean
  order: Order | null
  movable: boolean
  marks: { time: number; price: number; text: string }[]
  onLevel(name: "stop" | "target", price: number): void
}>(function PracticeChart(props, handle) {
  const el = React.useRef<HTMLDivElement>(null)
  const chart = React.useRef<Chart | null>(null)
  const push = React.useRef<((k: KLineData) => void) | null>(null)
  const selected = React.useRef<string | null>(null)
  const now = React.useRef(props)
  now.current = props

  React.useEffect(() => {
    const line = cssVar("--line")
    const muted = cssVar("--muted")
    const [up, down] = [cssVar("--up"), cssVar("--down")]
    const axis = { axisLine: { color: line }, tickLine: { color: line }, tickText: { color: muted, family: FONT, size: 11 } }
    const cross = { line: { color: muted }, text: { family: FONT, size: 11, backgroundColor: cssVar("--inv"), color: cssVar("--inv-ink"), borderColor: cssVar("--inv") } }
    const c = init(el.current!, {
      locale: lang,
      formatter: { formatDate: ({ timestamp, type, template }) => time(timestamp, now.current.at, now.current.open, type === "xAxis" && template === "HH:mm", type === "xAxis") },
      thousandsSeparator: { sign: "" },
      styles: {
        grid: { horizontal: { color: line }, vertical: { color: line } },
        candle: {
          bar: { upColor: up, downColor: down, noChangeColor: muted, upBorderColor: up, downBorderColor: down, noChangeBorderColor: muted, upWickColor: up, downWickColor: down, noChangeWickColor: muted },
          priceMark: { high: { color: muted, textFamily: FONT }, low: { color: muted, textFamily: FONT }, last: { upColor: up, downColor: down, noChangeColor: muted, text: { family: FONT, size: 11, color: cssVar("--paper") } } },
          tooltip: { showRule: "follow_cross", title: { show: false }, legend: { color: muted, family: FONT, size: 11 } },
        },
        indicator: { bars: [{ upColor: up + "88", downColor: down + "88", noChangeColor: muted }], lastValueMark: { show: false } },
        xAxis: axis,
        yAxis: axis,
        separator: { color: line },
        crosshair: { horizontal: cross, vertical: cross },
      },
    })!
    chart.current = c
    c.setSymbol({ ticker: "", pricePrecision: 1, volumePrecision: 0 })
    c.setPeriod({ type: "hour", span: 4 })
    c.setOffsetRightDistance(70)
    c.setBarSpace(6)
    c.setDataLoader({
      getBars: ({ type, callback }) => {
        const { bars, view } = now.current
        callback(type === "init" ? (view === "1d" ? daily(bars) : bars).map(kline) : [], false)
      },
      subscribeBar: ({ callback }) => void (push.current = callback),
      unsubscribeBar: () => void (push.current = null),
    })
    c.createIndicator({ name: "VOL", calcParams: [], createTooltipDataSource: () => ({ name: "", calcParamsText: "", features: [], legends: [] }) })
    const volume = c.getIndicators({ name: "VOL" })[0]
    if (volume) c.setPaneOptions({ id: volume.paneId, height: 54, minHeight: 40 })
    const size = new ResizeObserver(() => c.resize())
    size.observe(el.current!)
    return () => {
      size.disconnect()
      dispose(c)
      chart.current = null
    }
  }, [])

  // another chart: nothing drawn on the last one may stay
  React.useEffect(() => {
    chart.current?.removeOverlay()
    selected.current = null
  }, [props.id])
  React.useEffect(() => {
    chart.current?.setPeriod(props.view === "1d" ? { type: "day", span: 1 } : { type: "hour", span: 4 })
  }, [props.view])
  React.useEffect(() => {
    chart.current?.resetData()
  }, [props.id, props.open, props.view === "1d" ? props.bars.length : 0])

  // the lines of the order follow the numbers beside the chart, and the numbers follow the lines when they are dragged
  const o = props.order
  const dragged = React.useRef(false)
  /** Makes room on the price axis, so that a far stop or target is on the screen. Not while a line is dragged: the axis would run away from the finger. */
  const fit = () => {
    const all = now.current.order
    chart.current?.overrideYAxis({
      paneId: "candle_pane",
      gap: { top: 0.22, bottom: 0.1 }, // the names of the entry and the exit stand above the candles
      createRange: ({ defaultRange: d }) => {
        if (!all) return d
        const from = Math.min(d.from, all.stop, all.target)
        const to = Math.max(d.to, all.stop, all.target)
        const range = to - from
        return { from, to, range, realFrom: from, realTo: to, realRange: range, displayFrom: from, displayTo: to, displayRange: range }
      },
    })
  }
  React.useEffect(() => {
    if (!dragged.current) fit()
    const c = chart.current
    if (!c) return
    if (!o) return void c.removeOverlay({ groupId: "order" })
    for (const name of LEVELS) {
      const id = "order-" + name
      const points = [{ timestamp: c.getDataList().at(-1)?.timestamp ?? 0, value: o[name] }]
      const old = c.getOverlays({ id })[0]
      if (old) {
        if (Math.abs((old.points[0].value ?? 0) - o[name]) > 1e-9) c.overrideOverlay({ id, points })
      } else {
        const move = (e: OverlayEvent<unknown>, going: boolean) => {
          dragged.current = going
          if (name !== "entry") now.current.onLevel(name, e.overlay.points[0].value ?? 0)
          if (!going) requestAnimationFrame(fit)
        }
        c.createOverlay({ name: "level", id, groupId: "order", extendData: name, points, zLevel: 10, onPressedMoving: (e) => move(e, true), onPressedMoveEnd: (e) => move(e, false) })
      }
    }
  }, [o?.entry, o?.stop, o?.target, props.id])
  React.useEffect(() => {
    for (const name of LEVELS) chart.current?.overrideOverlay({ id: "order-" + name, lock: name === "entry" || !props.movable })
  }, [!o, props.movable])
  React.useEffect(() => {
    chart.current?.removeOverlay({ name: "simpleAnnotation" })
    const bar = props.view === "1d" ? 86_400 : BAR
    const muted = cssVar("--muted")
    for (const m of props.marks) chart.current?.createOverlay({ name: "simpleAnnotation", groupId: "marks", lock: true, extendData: m.text, styles: { text: { family: FONT, size: 11, backgroundColor: cssVar("--inv"), color: cssVar("--inv-ink"), borderColor: cssVar("--inv") }, line: { color: muted }, polygon: { color: muted } }, points: [{ timestamp: Math.floor(m.time / bar) * bar * 1000, value: m.price }] })
  }, [JSON.stringify(props.marks), props.view])

  React.useImperativeHandle(handle, () => ({
    draw: (name) =>
      void chart.current?.createOverlay({
        name,
        groupId: "mine",
        mode: "weak_magnet",
        modeSensitivity: 10,
        styles: { line: { color: MINE }, point: { color: MINE, activeColor: MINE }, text: { family: FONT, size: 10, color: MINE, backgroundColor: cssVar("--card"), borderColor: cssVar("--card") } },
        onSelected: (e) => void (selected.current = e.overlay.id),
        onDeselected: () => void (selected.current = null),
      }),
    remove(all) {
      const id = selected.current ?? chart.current?.getOverlays({ groupId: "mine" }).at(-1)?.id // nothing selected: the last one
      if (all) chart.current?.removeOverlay({ groupId: "mine" })
      else if (id) chart.current?.removeOverlay({ id })
      selected.current = null
    },
    push: (b) => void (now.current.view === "4h" && push.current?.(kline(b))),
  }))

  return <div ref={el} className="h-[340px] w-full sm:h-[440px]" />
})
