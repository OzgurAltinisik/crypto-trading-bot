import assert from "node:assert/strict"
import { test } from "node:test"

import type { Bot, Trade } from "../src/lib/api.ts"
import { asVote, byLuck, DAY, dayOf, FIRST, majority, record, results, right, running, sideAt, streak } from "../src/lib/forecast.ts"
import * as server from "../server/votes.ts"

const candle = (day: number, open: number, close: number) => ({ time: (day * DAY) / 1000, open, high: Math.max(open, close), low: Math.min(open, close), close })
const D = FIRST

test("a vote is judged by the candle of the next day, and only once that is over", () => {
  const k = [candle(D - 1, 50, 60), candle(D, 100, 90), candle(D + 1, 100, 103), candle(D + 2, 100, 98)]
  assert.deepEqual(results(k, D + 2), { [D]: 3.0000000000000027 }) // the candle of day D itself was still open to votes
  assert.equal(Math.round(running(k, D + 2)!), -2)
  assert.deepEqual(Object.keys(results(k, D + 3)), [String(D), String(D + 1)])
  assert.equal(running(k, D + 9), null)
  assert.ok(right("u", 0.1) && right("d", -0.1) && !right("u", -0.1) && !right("u", 0) && !right("d", 0))
  assert.equal(dayOf(Date.UTC(2027, 0, 1, 23, 59)), server.dayOf(Date.UTC(2027, 0, 1)))
})

test("a crowd needs ten people and a majority", () => {
  assert.deepEqual([majority([6, 4]), majority([4, 6]), majority([5, 5]), majority([6, 3]), majority(undefined)], ["u", "d", null, null, null])
})

test("the record counts only answered and settled questions", () => {
  const settled = { [D]: 1, [D + 1]: -2, [D + 2]: 3, [D + 3]: 1 }
  assert.deepEqual(record((d) => ({ [D]: "u", [D + 1]: "u", [D + 3]: "u", [D + 4]: "u" })[d] as "u" | undefined, settled), { answers: 3, right: 2 })
  assert.equal(streak({ [D]: "u", [D + 1]: "u", [D + 2]: "u", [D + 3]: "u" }, settled), 2)
  assert.equal(streak({ [D]: "u", [D + 1]: "d", [D + 3]: "u" }, settled), 3) // a day off does not end it
  assert.equal(streak({ [D + 3]: "d" }, settled), 0)
  assert.equal(streak({}, settled), 0)
})

test("the share of luck is the tail of the coin toss", () => {
  assert.equal(byLuck({ answers: 4, right: 4 }), 62.5)
  assert.equal(byLuck({ answers: 5, right: 0 }), 1000)
  assert.equal(Math.round(byLuck({ answers: 30, right: 20 })), 49)
  assert.ok(Math.abs(byLuck({ answers: 9, right: 5 }) - 500) < 1e-9)
  assert.ok(byLuck({ answers: 900, right: 450 }) > 500 && byLuck({ answers: 900, right: 600 }) < 1e-6)
})

test("the AI's side is taken at the close, never from later", () => {
  const at = Date.UTC(2027, 0, 2)
  const iso = (h: number) => new Date(at + h * 3600_000).toISOString()
  const bot = (over: Partial<Bot>) => ({ id: "btc_ai", timeframe: "4h", last_candle: iso(20), position: null, ...over }) as Bot
  const trade = (from: number, to: number, side: "long" | "short", id = "btc_ai") => ({ bot_id: id, entry_time: iso(from), exit_time: iso(to), side }) as Trade
  const open = (h: number, side?: "short") => bot({ position: { entry_time: iso(h), side } as Bot["position"] })
  assert.equal(sideAt(open(0), [], at), "long")
  assert.equal(sideAt(open(-5, "short"), [], at), "short")
  assert.equal(sideAt(open(4), [], at), "none") // entered after voting had closed
  assert.equal(sideAt(open(4), [trade(-30, 2, "short")], at), "short")
  assert.equal(sideAt(bot({}), [trade(-30, 0, "short"), trade(-30, 9, "long", "btc_donchian_4h")], at), "none")
  assert.equal(sideAt(bot({ last_candle: iso(-4) }), [], at), "none") // the candle that ends at the close is in
  assert.equal(sideAt(bot({ last_candle: iso(-8) }), [], at), null) // the computer was off
  assert.deepEqual([asVote("long"), asVote("short"), asVote("none"), asVote(null)], ["u", "d", null, null])
})
