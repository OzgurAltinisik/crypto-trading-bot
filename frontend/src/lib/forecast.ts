// "Chart of the day": the arithmetic of the page (forecast.tsx). Days are counted from 1970 in UTC, like in server/votes.ts.
import type { Bot, Candle, Side, Trade } from "./api"

export type Vote = "u" | "d"
export type Votes = Record<string, Vote>
export type Counts = Record<string, [number, number]>

export const DAY = 86_400_000
/** The first question. Before it nobody was asked, so neither the crowd nor the AI has a record. */
export const FIRST = Date.UTC(2026, 11, 27) / DAY
/** A crowd of fewer people is no crowd. */
export const CROWD = 10
export const dayOf = (now: number) => Math.floor(now / DAY)

/** Change in percent over the 24 hours a question was about, for every question whose candle is over. */
export function results(candles: Candle[], today: number): Record<string, number> {
  const out: Record<string, number> = {}
  for (const k of candles) {
    const day = dayOf(k.time * 1000)
    if (day < today && day > FIRST) out[day - 1] = (k.close / k.open - 1) * 100
  }
  return out
}

/** How it stands with yesterday's question, whose 24 hours are running. */
export function running(candles: Candle[], today: number): number | null {
  const k = candles.find((c) => dayOf(c.time * 1000) === today)
  return k ? (k.close / k.open - 1) * 100 : null
}

export const right = (vote: Vote, change: number) => (vote === "u" ? change > 0 : change < 0)

/** What most people said; null when too few voted or both sides were even. */
export function majority(counts: [number, number] | undefined): Vote | null {
  if (!counts || counts[0] + counts[1] < CROWD || counts[0] === counts[1]) return null
  return counts[0] > counts[1] ? "u" : "d"
}

const BAR: Record<string, number> = { h: 3600_000, d: DAY }
/** On which side the bot stood at a moment: "none" without a trade, null when it had not worked through that moment yet. */
export function sideAt(bot: Bot, trades: Trade[], at: number): Side | "none" | null {
  const bar = parseInt(bot.timeframe) * (BAR[bot.timeframe.slice(-1)] ?? 3600_000)
  if (!bot.last_candle || Date.parse(bot.last_candle) + bar < at) return null
  const p = bot.position
  if (p && Date.parse(p.entry_time) <= at) return p.side ?? "long"
  const t = trades.find((x) => x.bot_id === bot.id && Date.parse(x.entry_time) <= at && at < Date.parse(x.exit_time))
  return t ? (t.side ?? "long") : "none"
}
export const asVote = (side: Side | "none" | null): Vote | null => (side === "long" ? "u" : side === "short" ? "d" : null)

export type Score = { answers: number; right: number }
/** Counts only questions that are settled and were answered. */
export function record(answer: (day: number) => Vote | null | undefined, settled: Record<string, number>): Score {
  const r = { answers: 0, right: 0 }
  for (const [day, change] of Object.entries(settled)) {
    const a = answer(Number(day))
    if (!a) continue
    r.answers++
    if (right(a, change)) r.right++
  }
  return r
}

/** Right answers in a row up to the newest settled one; a day without an answer is skipped. */
export function streak(votes: Votes, settled: Record<string, number>): number {
  let n = 0
  for (const day of Object.keys(settled).map(Number).sort((a, b) => b - a)) {
    const v = votes[day]
    if (!v) continue
    if (!right(v, settled[day])) break
    n++
  }
  return n
}

/** Of 1,000 people who toss a coin instead, how many would do at least as well. */
export function byLuck({ answers, right }: Score): number {
  let p = 0.5 ** answers // no right answer at all
  let tail = right === 0 ? p : 0
  for (let k = 1; k <= answers; k++) {
    p *= (answers - k + 1) / k
    if (k >= right) tail += p
  }
  return Math.min(1000, tail * 1000)
}
