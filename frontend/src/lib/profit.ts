import type { Bot } from "./api"

/** What the bot would have if its open trade were closed now. `balance` changes only when a trade closes. */
export function equity(b: Bot): number {
  const p = b.position
  if (!p || p.unrealized_pct == null) return b.balance
  const size = p.qty != null ? p.qty * p.entry_price : b.balance
  return b.balance + (size * p.unrealized_pct) / 100
}

/** Profit since the start in percent, the open trade included. */
export const profitPct = (b: Bot): number => (equity(b) / b.initial_balance - 1) * 100

/** Without a single trade there is no result yet, only the starting money. */
export const hasTraded = (b: Bot): boolean => b.position != null || b.stats.trades > 0
