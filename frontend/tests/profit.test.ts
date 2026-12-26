import assert from "node:assert/strict"
import { test } from "node:test"

import type { Bot } from "../src/lib/api.ts"
import { equity, hasTraded, profitPct } from "../src/lib/profit.ts"

const bot = (over: object) => ({ initial_balance: 10_000, balance: 10_000, position: null, stats: { trades: 0 }, ...over }) as unknown as Bot

test("the open trade counts with the money that is in it, not with the whole balance", () => {
  const b = bot({ position: { qty: 2, entry_price: 1_500, unrealized_pct: -2 } }) // 3,000 of 10,000 in the market
  assert.equal(equity(b), 9_940)
  assert.ok(Math.abs(profitPct(b) + 0.6) < 1e-9)
  assert.equal(hasTraded(b), true)
})

test("an open trade comes on top of what earlier trades made", () => {
  assert.equal(equity(bot({ balance: 11_000, position: { qty: 1, entry_price: 1_000, unrealized_pct: 10 } })), 11_100)
  assert.equal(equity(bot({ position: { qty: null, entry_price: 1_000, unrealized_pct: 1 } })), 10_100) // no size stored: all in
})

test("no trade, no result; a missing price changes nothing", () => {
  assert.equal(profitPct(bot({})), 0)
  assert.equal(hasTraded(bot({})), false)
  assert.equal(hasTraded(bot({ balance: 9_900, stats: { trades: 1 } })), true)
  assert.equal(equity(bot({ position: { qty: 1, entry_price: 1_000 } })), 10_000)
})
