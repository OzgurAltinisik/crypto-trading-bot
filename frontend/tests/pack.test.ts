import assert from "node:assert/strict"
import { test } from "node:test"

import type { Bot } from "../src/lib/api.ts"
import { atPrice, type Charts, unpackBacktest, unpackChart, working } from "../src/lib/pack.ts"

const H4 = 4 * 3600
const time = Array.from({ length: 60 }, (_, i) => 1_700_000_000 + i * H4)
const up = time.map((_, i) => 100 + i)
const charts = {
  saved: "2026-12-25T08:00:00+00:00",
  candles: { "BTC/USDT 4h": { time, open: up, high: up, low: up, close: up } },
  bots: {
    btc: {
      market: "BTC/USDT 4h",
      lines: { "EMA trend": { from: time[10], values: time.slice(10).map((_, i) => (i === 3 ? null : i)) } },
      markers: [{ time: time[2], kind: "entry", source: "backtest", side: "short", price: 102 }, { time: time[58], kind: "exit", source: "backtest", side: "short", price: 158 }],
      position: null,
      backtest: { start: "2024-01-01", metrics: {}, trades: [], equity: { time: [1, 2, 3], value: [10, null, 12] }, buy_hold: { time: [1, 2, 3], value: [1, 2, 3] } },
    },
  },
  exams: [],
} as unknown as Charts

test("a chart is cut to the days asked for, lines and arrows with it", () => {
  const all = unpackChart(charts, "btc", 730)
  assert.equal(all.candles.length, 60)
  assert.deepEqual(all.lines["EMA trend"][0], { time: time[10], value: 0 })
  assert.equal(all.lines["EMA trend"].length, 49) // 50 values, one missing
  assert.equal(all.markers.length, 2)
  const two = unpackChart(charts, "btc", 2)
  assert.equal(two.candles.length, 13)
  assert.deepEqual(two.candles.at(-1), { time: time[59], open: 159, high: 159, low: 159, close: 159 })
  assert.deepEqual(two.lines["EMA trend"].at(-1), { time: time[59], value: 49 })
  assert.deepEqual(two.markers.map((m) => m.kind), ["exit"])
})

test("gaps in a curve are left out", () => {
  const b = unpackBacktest(charts, "btc")
  assert.deepEqual(b.equity, [{ time: 1, value: 10 }, { time: 3, value: 12 }])
  assert.equal(b.start, "2024-01-01")
})

const bot = { timeframe: "4h", last_candle: "2026-12-25T04:00:00+00:00", fee: 0.001, position: null } as unknown as Bot

test("the bots count as working until the next candle is 15 minutes late", () => {
  assert.equal(working([bot], Date.parse("2026-12-25T12:14:00Z")), true) // the 04:00 candle closed at 08:00, the next one at 12:00
  assert.equal(working([bot], Date.parse("2026-12-25T12:16:00Z")), false)
  assert.equal(working([{ ...bot, last_candle: null }], 0), false)
})

test("open profit follows the live price, for shorts too", () => {
  const open = (side: "long" | "short") => atPrice({ ...bot, position: { entry_price: 100, side } } as unknown as Bot, 90, -1).position!.unrealized_pct!
  assert.ok(Math.abs(open("long") - (0.9 * 0.999 - 1) * 100) < 1e-9)
  assert.ok(Math.abs(open("short") - (1 - 0.9 * 1.001) * 100) < 1e-9)
})
