import { ArrowDownRight, ArrowUpRight, Inbox } from "lucide-react"

import { Frame, SectionTitle, Tag } from "@/components/frame"
import type { Signal, Trade } from "@/lib/api"
import { money, pct, pct0, tone, usd, when } from "@/lib/format"
import { t } from "@/lib/text"
import { cn } from "@/lib/utils"

function Empty({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 border border-dashed border-line-strong bg-paper px-3 py-3 text-[13px] text-muted">
      <Inbox className="mt-0.5 size-4 shrink-0" />
      <span>{children}</span>
    </div>
  )
}

/** Live signals; falls back to the latest backtest trades while there are few. */
export function SignalsPanel({ signals, backtestTrades }: { signals: Signal[] | null; backtestTrades: Trade[] }) {
  const few = (signals?.length ?? 0) < 5
  return (
    <Frame innerClassName="flex h-full flex-col p-4 sm:p-5">
      <SectionTitle eyebrow={t.signals.eyebrow} title={t.signals.title} />
      {signals && signals.length > 0 ? (
        <ul className="divide-y divide-line">
          {signals.slice(0, 8).map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-3 py-2.5 text-[13px]">
              <span className="flex items-center gap-2.5">
                {s.side === "BUY" ? <Tag tone="up">{t.chart.buy}</Tag> : <Tag tone="down">{t.chart.sell}</Tag>}
                <span className="text-muted">{when(s.candle_time)}</span>
              </span>
              <span className="tabular text-right">
                {money(s.price)}
                <span className="block text-[11px] text-faint">{s.acted ? t.signals.acted : t.signals.skipped}</span>
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <Empty>{t.signals.empty}</Empty>
      )}
      {few && backtestTrades.length > 0 && (
        <div className="mt-5">
          <div className="mb-1 font-mono text-[10.5px] tracking-[0.06em] text-faint">{t.signals.fromBacktest}</div>
          <ul className="divide-y divide-line">
            {backtestTrades.slice(0, 6).map((x, i) => (
              <li key={i} className="flex items-center justify-between gap-3 py-2 text-[12.5px]">
                <span className="text-muted">
                  {when(x.entry_time)} <span className="text-faint">→</span> {when(x.exit_time)}
                </span>
                <span className={cn("tabular inline-flex items-center gap-1 font-semibold", tone(x.pnl_pct))}>
                  {x.pnl_pct > 0 ? <ArrowUpRight className="size-3.5" /> : <ArrowDownRight className="size-3.5" />}
                  {pct(x.pnl_pct, 1)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Frame>
  )
}

export function TradesTable({
  trades,
  backtestTrades,
  botId,
  tab,
  setTab,
  onlySelected,
  setOnlySelected,
}: {
  trades: Trade[] | null
  backtestTrades: Trade[] | null
  botId: string
  tab: "live" | "backtest"
  setTab: (t: "live" | "backtest") => void
  onlySelected: boolean
  setOnlySelected: (v: boolean) => void
}) {
  const rows = tab === "live" ? trades : backtestTrades
  const tabs: ["live" | "backtest", string, number | undefined][] = [
    ["live", t.trades.live, trades?.length],
    ["backtest", t.nav.backtest, backtestTrades?.length],
  ]
  return (
    <Frame innerClassName="p-4 sm:p-5" id="islemler">
      <SectionTitle
        eyebrow={tab === "live" ? t.trades.allBots : t.trades.last50(botId)}
        title={t.trades.title}
        right={
          <div className="flex flex-wrap items-center gap-4">
            {tab === "live" && (
              <label className="inline-flex cursor-pointer items-center gap-2 text-[12.5px] text-muted select-none">
                <input type="checkbox" className="size-3.5 accent-[var(--ink)]" checked={onlySelected} onChange={(e) => setOnlySelected(e.target.checked)} />
                {t.trades.onlySelected}
              </label>
            )}
            <div className="inline-flex border border-line bg-paper p-0.5" role="tablist" aria-label={t.trades.source}>
              {tabs.map(([key, label, n]) => (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={tab === key}
                  onClick={() => setTab(key)}
                  className={cn("px-3 py-1 text-[12.5px] transition-colors", tab === key ? "bg-inv text-inv-ink" : "text-muted hover:text-ink")}
                >
                  {label}
                  {n != null && <span className="ml-1.5 font-mono text-[10.5px] opacity-70">{n}</span>}
                </button>
              ))}
            </div>
          </div>
        }
      />
      {rows && rows.length === 0 ? (
        <Empty>
          {tab === "live"
            ? t.trades.emptyLive
            : t.trades.emptyBacktest}
        </Empty>
      ) : !rows ? (
        <div className="grid h-32 place-items-center text-sm text-muted">{t.loading}</div>
      ) : (
        <div className="-mx-4 overflow-x-auto sm:mx-0">
          <table className="w-full min-w-[640px] border-collapse text-[13px]">
            <thead>
              <tr className="border-b border-line text-left font-mono text-[10.5px] tracking-[0.06em] text-faint">
                <th className="px-4 py-2 font-normal sm:px-2">{t.trades.head[0]}</th>
                <th className="px-2 py-2 font-normal">{t.trades.head[1]}</th>
                <th className="px-2 py-2 font-normal">{t.trades.head[2]}</th>
                <th className="px-2 py-2 font-normal">{t.trades.head[3]}</th>
                <th className="px-2 py-2 text-right font-normal">{t.trades.head[4]}</th>
                <th className="px-2 py-2 text-right font-normal">{t.trades.head[5]}</th>
                <th className="px-2 py-2 text-right font-normal">{t.trades.head[6]}</th>
                <th className="px-2 py-2 text-right font-normal">{t.trades.head[7]}</th>
                <th className="px-4 py-2 font-normal sm:px-2">{t.trades.head[8]}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((x, i) => (
                <tr key={x.id ?? i} className="border-b border-line last:border-0">
                  <td className="px-4 py-2.5 font-medium sm:px-2">
                    {x.bot_id ?? botId}
                    {tab === "backtest" && <span className="ml-2 font-mono text-[10.5px] font-normal text-faint">bt</span>}
                  </td>
                  <td className="px-2 py-2.5 text-muted">{x.side === "short" ? "Short" : "Long"}</td>
                  <td className="px-2 py-2.5 text-muted">{when(x.entry_time)}</td>
                  <td className="px-2 py-2.5 text-muted">{when(x.exit_time)}</td>
                  <td className="tabular px-2 py-2.5 text-right">{money(x.entry_price)}</td>
                  <td className="tabular px-2 py-2.5 text-right">{money(x.exit_price)}</td>
                  <td className="tabular px-2 py-2.5 text-right text-muted">{pct0(x.position_pct)}</td>
                  <td className={cn("tabular px-2 py-2.5 text-right font-semibold", tone(x.pnl_pct))}>
                    {pct(x.pnl_pct)}
                    <span className="block text-[11px] font-normal">{usd(x.pnl_usd)}</span>
                  </td>
                  <td className="px-4 py-2.5 text-muted sm:px-2">{t.trades.reasons[x.reason] ?? x.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Frame>
  )
}
