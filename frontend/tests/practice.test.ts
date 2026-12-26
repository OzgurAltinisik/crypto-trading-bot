import assert from "node:assert/strict"
import { test } from "node:test"

import { atr, BAR, type Bar, COINS, coinToss, COST, daily, type Done, LONGEST, type Order, pick, play, scaled, settle, START, summary, valid, WAIT, worth } from "../src/lib/practice.ts"

const bar = (i: number, open: number, high: number, low: number, close: number): Bar => ({ time: i * BAR, open, high, low, close, volume: 1 })
const long: Order = { way: 1, entry: 100, stop: 98, target: 104 }
const short: Order = { way: -1, entry: 100, stop: 102, target: 96 }
const never = async () => assert.fail("no finer candles needed")
const fee = (COST * 100) / 2 // in R: the stop is 2 away
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`)

test("a question has its past behind it and its whole future before today", () => {
  const now = Date.UTC(2026, 11, 26, 13)
  let seed = 1
  const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647
  const seen = new Set<string>()
  for (let i = 0; i < 5000; i++) {
    const q = pick(random, now)
    seen.add(q.coin)
    assert.ok(q.at % BAR === 0 && q.at - COINS[q.coin] >= 169 * 86_400, "history")
    assert.ok(q.at + (WAIT + LONGEST) * BAR <= now / 1000, "future")
    assert.ok(q.aim >= 1000 && q.aim < 9000)
  }
  assert.equal(seen.size, Object.keys(COINS).length)
  for (const edge of [0, 0.9999999]) assert.ok(pick(() => edge, now).at % BAR === 0)
})

test("target, stop and a gap over the stop, both ways", async () => {
  assert.equal(await settle(long, bar(1, 100, 103.9, 98.1, 101), never), null)
  near((await settle(long, bar(1, 100, 104, 99, 103), never))!.r, 2 - fee)
  near((await settle(long, bar(1, 100, 101, 98, 99), never))!.r, -1 - fee)
  near((await settle(long, bar(1, 97, 97.5, 96, 97), never))!.r, -1.5 - fee) // it opened below the stop
  near((await settle(short, bar(1, 100, 101, 96, 97), never))!.r, 2 - fee)
  near((await settle(short, bar(1, 103, 104, 101, 101), never))!.r, -1.5 - fee)
})

test("when one candle holds both, its minutes decide, and in doubt it was the stop", async () => {
  const wild = bar(5, 100, 105, 97, 101)
  const minutes = (list: [number, number][]) => async (from: number) => (assert.equal(from, 5 * BAR), list.map(([low, high], i) => ({ time: from + i * 60, open: 100, high, low, close: 100 })))
  assert.equal((await settle(long, wild, minutes([[99, 101], [100, 104.5], [97, 100]])))!.why, "target")
  assert.equal((await settle(long, wild, minutes([[99, 101], [97.9, 100], [100, 105]])))!.why, "stop")
  assert.equal((await settle(long, wild, minutes([[97, 105]])))!.why, "stop")
  for (const nothing of [async () => [], async () => Promise.reject(new Error("offline"))]) near((await settle(long, wild, nothing))!.r, -1 - fee)
})

test("a trade ends after 30 days at that price; nothing later counts", async () => {
  const flat = Array.from({ length: LONGEST + 20 }, (_, i) => bar(i, 101, 101.5, 100.5, 101))
  flat[LONGEST] = bar(LONGEST, 101, 110, 90, 101)
  const out = await play(long, flat, never)
  assert.deepEqual([out.why, out.at], ["time", LONGEST * BAR])
  near(out.r, 0.5 - fee)
})

test("the coin toss is the mean of both ways with the same distances", async () => {
  const up = [bar(0, 100, 101, 99, 100), bar(1, 100, 105, 99, 104)]
  near(await coinToss(long, up, never), (2 - fee + (-1 - fee)) / 2)
  near(await coinToss(short, up, never), (2 - fee + (-1 - fee)) / 2)
})

test("results do not change when the price is rescaled", async () => {
  const k = 37.123
  const o = { ...long, entry: long.entry * k, stop: long.stop * k, target: long.target * k }
  const b = [bar(0, 100, 101, 99, 100), bar(1, 97, 98, 95, 96)]
  near((await play(o, b.map((x) => scaled(x, k)), never)).r, (await play(long, b, never)).r)
  near(scaled(bar(0, 1, 2, 1, 2), k).volume, 1 / k)
})

test("orders on the wrong side are refused", () => {
  assert.ok(valid(long) && valid(short))
  for (const o of [{ ...long, stop: 101 }, { ...long, target: 99 }, { ...short, stop: 99 }, { ...short, target: 101 }, { ...long, stop: 100 }, { ...short, target: -5 }, { ...long, stop: NaN }]) assert.ok(!valid(o))
  near(worth(long, 100), -fee)
})

test("daily candles and the average range", () => {
  const b = [bar(4, 10, 12, 9, 11), bar(5, 11, 15, 10, 14), bar(6, 14, 16, 13, 15)]
  assert.deepEqual(daily(b), [{ time: 0, open: 10, high: 15, low: 9, close: 14, volume: 2 }, { time: 86_400, open: 14, high: 16, low: 13, close: 15, volume: 1 }])
  assert.equal(b[0].high, 12) // the 4h candles stay as they were
  near(atr([bar(0, 10, 11, 9, 10), bar(1, 14, 15, 14, 15)]), (2 + 5) / 2)
})

test("the score: balance, mean and what luck can explain", () => {
  const d = (r: number, toss = 0): Done => ({ coin: "BTC", at: 0, way: 1, r, why: "closed", toss })
  assert.deepEqual(summary([]), { trades: 0, wins: 0, mean: 0, toss: 0, balance: START, verdict: "early" })
  const two = summary([d(2), d(-1)])
  near(two.balance, START * 1.02 * 0.99)
  assert.deepEqual([two.trades, two.wins, two.mean, two.verdict], [2, 1, 0.5, "early"])
  const many = (wins: number, n: number) => summary(Array.from({ length: n }, (_, i) => d(i < wins ? 2 : -1, -0.05)))
  assert.deepEqual([many(8, 20).verdict, many(14, 20).verdict, many(0, 20).verdict, many(17, 50).verdict], ["luck", "better", "worse", "luck"])
})
