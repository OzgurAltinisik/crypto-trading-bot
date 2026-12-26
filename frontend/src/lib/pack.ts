// Reads back what cryptobot/publish.py packs: one list per field instead of one object per candle.
import type { Backtest, Bot, Candle, ChartData, Exam, Marker, Overview, Point, Position, Signal, SiteConfig, Trade } from "./api"

export type Columns = { time: number[] } & Record<string, (number | null)[]>
export type State = { saved: string; overview: Overview; config: SiteConfig; trades: Trade[]; signals: Record<string, Signal[]> }
export type PackedBot = {
  market: string
  lines: Record<string, { from: number; values: (number | null)[] }>
  markers: Marker[]
  position: Position | null
  backtest: Omit<Backtest, "equity" | "buy_hold"> & { equity: Columns; buy_hold: Columns }
}
export type Charts = { saved: string; candles: Record<string, Columns>; bots: Record<string, PackedBot>; exams: Exam[] }

export function unpackChart(c: Charts, id: string, days: number): ChartData {
  const b = c.bots[id]
  const k = c.candles[b.market]
  const last = k.time.length - 1
  const first = k.time.findIndex((t) => t >= k.time[last] - days * 86400)
  const rows = k.time.map((_, i) => i).slice(first)
  const candles = rows.map((i) => ({ time: k.time[i], open: k.open[i], high: k.high[i], low: k.low[i], close: k.close[i] }) as Candle)
  const lines: Record<string, Point[]> = {}
  for (const [name, l] of Object.entries(b.lines)) {
    const shift = k.time.indexOf(l.from)
    lines[name] = rows.flatMap((i) => (i >= shift && l.values[i - shift] != null ? [{ time: k.time[i], value: l.values[i - shift] as number }] : []))
  }
  return { candles, lines, markers: b.markers.filter((m) => m.time >= k.time[first]), position: b.position }
}

const points = (c: Columns): Point[] => c.time.flatMap((time, i) => (c.value[i] == null ? [] : [{ time, value: c.value[i] as number }]))

export function unpackBacktest(c: Charts, id: string): Backtest {
  const { equity, buy_hold, ...rest } = c.bots[id].backtest
  return { ...rest, equity: points(equity), buy_hold: points(buy_hold) }
}

const HOURS: Record<string, number> = { m: 1 / 60, h: 1, d: 24 }

/** The bots are at work if the newest candle they decided on is not older than the one that should have come by now (15 minutes of grace). */
export function working(bots: Bot[], now: number): boolean {
  return bots.some((b) => {
    const hours = parseInt(b.timeframe) * (HOURS[b.timeframe.slice(-1)] ?? 1)
    return b.last_candle != null && now < Date.parse(b.last_candle) + 2 * hours * 3600_000 + 15 * 60_000
  })
}

/** The bot as it stands at this price. */
export function atPrice(b: Bot, last: number, change: number): Bot {
  const p = b.position
  if (!p) return { ...b, price: last, change_24h_pct: change }
  const fee = b.fee ?? 0
  const pnl = p.side === "short" ? 1 - (last * (1 + fee)) / p.entry_price : (last * (1 - fee)) / p.entry_price - 1
  return { ...b, price: last, change_24h_pct: change, position: { ...p, unrealized_pct: pnl * 100 } }
}
