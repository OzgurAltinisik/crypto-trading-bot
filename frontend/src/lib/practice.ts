// The practice page: a chart from the past without its name and date, one trade on it, and what became of it.
import type { Candle } from "./api"

export type Bar = Candle & { volume: number }
/** The minutes of a 4h candle, for the moment both the stop and the target lie inside it. */
export type Finer = (time: number) => Promise<Candle[]>

export const BAR = 14_400 // seconds of a candle
export const PAST = 1000 // candles before the question
export const WAIT = 180 // candles one may let pass before trading
export const LONGEST = 180 // a trade is closed after 30 days
export const COST = 0.001 // fees of both sides together, part of the price
export const RISK = 0.01 // part of the virtual balance that is lost at the stop
export const START = 10_000
export const ENOUGH = 20 // trades before the score says anything about skill

const day = (y: number, m: number, d: number) => Date.UTC(y, m - 1, d) / 1000
/** First day on Binance. */
export const COINS: Record<string, number> = {
  BTC: day(2017, 8, 17), ETH: day(2017, 8, 17), BNB: day(2017, 11, 6), LTC: day(2017, 12, 13), ADA: day(2018, 4, 17), XRP: day(2018, 5, 4),
  TRX: day(2018, 6, 11), LINK: day(2019, 1, 16), DOGE: day(2019, 7, 5), SOL: day(2020, 8, 11), DOT: day(2020, 8, 18), AVAX: day(2020, 9, 22),
}

export type Question = { coin: string; at: number; aim: number }
/** A random moment with half a year of candles behind it and all it can need before it. `aim`: what the price is rescaled to. */
export function pick(random: () => number, now: number): Question {
  const coins = Object.keys(COINS)
  const coin = coins[Math.floor(random() * coins.length)]
  const first = COINS[coin] + 170 * 86_400
  const last = now / 1000 - (WAIT + LONGEST + 1) * BAR
  return { coin, at: Math.floor((first + random() * (last - first)) / BAR) * BAR, aim: 1000 + random() * 8000 }
}

export const scaled = <T extends Candle>(c: T, k: number): T => ({ ...c, open: c.open * k, high: c.high * k, low: c.low * k, close: c.close * k, ...("volume" in c && { volume: Number(c.volume) / k }) })

/** Bigger candles out of 4h ones, for the daily view. */
export function daily(bars: Bar[]): Bar[] {
  const out: Bar[] = []
  for (const b of bars) {
    const time = Math.floor(b.time / 86_400) * 86_400
    const last = out[out.length - 1]
    if (last?.time === time) Object.assign(last, { high: Math.max(last.high, b.high), low: Math.min(last.low, b.low), close: b.close, volume: last.volume + b.volume })
    else out.push({ ...b, time })
  }
  return out
}

/** Average true range of the last 14 candles: a first stop that is not inside the noise. */
export function atr(bars: Candle[]): number {
  const last = bars.slice(-14)
  return last.reduce((s, b, i) => s + Math.max(b.high, last[i - 1]?.close ?? b.high) - Math.min(b.low, last[i - 1]?.close ?? b.low), 0) / last.length
}

export type Order = { way: 1 | -1; entry: number; stop: number; target: number }
export type Outcome = { why: "target" | "stop" | "time" | "closed"; r: number; at: number }

export const valid = (o: Order) => o.way * (o.entry - o.stop) > 0 && o.way * (o.target - o.entry) > 0 && o.stop > 0 && o.target > 0
/** What leaving at this price brings, in units of the risk, after fees. */
export const worth = (o: Order, price: number) => (o.way * (price - o.entry) - COST * o.entry) / Math.abs(o.entry - o.stop)

/** What one candle does to the trade; null when it goes on. In doubt the stop came first. */
export async function settle(o: Order, c: Candle, finer: Finer): Promise<Outcome | null> {
  const stop = (x: Candle) => (o.way === 1 ? x.low <= o.stop : x.high >= o.stop)
  const goal = (x: Candle) => (o.way === 1 ? x.high >= o.target : x.low <= o.target)
  const stopped = (x: Candle): Outcome => ({ why: "stop", r: worth(o, o.way === 1 ? Math.min(x.open, o.stop) : Math.max(x.open, o.stop)), at: c.time }) // a gap costs more than the stop
  const reached: Outcome = { why: "target", r: worth(o, o.target), at: c.time }
  if (stop(c) && goal(c)) {
    for (const m of await finer(c.time).catch(() => [])) {
      if (stop(m)) return stopped(m)
      if (goal(m)) return reached
    }
    return stopped({ ...c, open: o.stop })
  }
  return stop(c) ? stopped(c) : goal(c) ? reached : null
}

/** The trade left alone until it ends. */
export async function play(o: Order, bars: Candle[], finer: Finer): Promise<Outcome> {
  const all = bars.slice(0, LONGEST)
  for (const b of all) {
    const out = await settle(o, b, finer)
    if (out) return out
  }
  const last = all[all.length - 1]
  return { why: "time", r: worth(o, last.close), at: last.time + BAR }
}

/** Someone who tosses a coin at the same moment, with the same distances: the average of both ways. */
export async function coinToss(o: Order, bars: Candle[], finer: Finer): Promise<number> {
  const other: Order = { way: o.way === 1 ? -1 : 1, entry: o.entry, stop: 2 * o.entry - o.stop, target: 2 * o.entry - o.target }
  return ((await play(o, bars, finer)).r + (await play(other, bars, finer)).r) / 2
}

export type Done = { coin: string; at: number; way: 1 | -1; r: number; why: Outcome["why"]; toss: number }
export type Summary = { trades: number; wins: number; mean: number; toss: number; balance: number; verdict: "early" | "better" | "worse" | "luck" }

export function summary(list: Done[]): Summary {
  const n = list.length
  const mean = (f: (d: Done) => number) => (n ? list.reduce((s, d) => s + f(d), 0) / n : 0)
  const gap = mean((d) => d.r - d.toss)
  const spread = Math.sqrt(list.reduce((s, d) => s + (d.r - d.toss - gap) ** 2, 0) / Math.max(1, n - 1) / Math.max(1, n))
  const verdict = n < ENOUGH ? "early" : gap > 2 * spread ? "better" : gap < -2 * spread ? "worse" : "luck"
  return { trades: n, wins: list.filter((d) => d.r > 0).length, mean: mean((d) => d.r), toss: mean((d) => d.toss), balance: list.reduce((b, d) => b * (1 + RISK * d.r), START), verdict }
}
