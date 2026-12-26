import { Frame, Tag } from "@/components/frame"
import type { Bot, Metrics } from "@/lib/api"
import { ago, money, pct, pct0, tone, usd0 } from "@/lib/format"
import { locale } from "@/lib/lang"
import { equity, hasTraded, profitPct } from "@/lib/profit"
import { t } from "@/lib/text"
import { cn } from "@/lib/utils"

/** `past`: the bot's backtest since 2024. It stands beside the live result and is always named as a test. */
export function BotCard({ bot, past, active, onSelect }: { bot: Bot; past?: Metrics; active: boolean; onSelect: () => void }) {
  const p = bot.position
  const traded = hasTraded(bot)
  const profit = profitPct(bot)
  const [base, quote] = bot.symbol.split("/")
  // last time the bot actually traded: the open position's entry or the last exit
  const last = [p?.entry_time, bot.last_exit].filter(Boolean).sort().pop() ?? null
  return (
    <Frame
      as="button"
      hover
      active={active}
      onClick={onSelect}
      aria-pressed={active}
      className="block w-full cursor-pointer text-left"
      innerClassName="flex flex-col gap-3 p-4"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-[15px] font-semibold tracking-tight">
            {bot.name ?? (
              <>
                {base}
                <span className="text-faint">/{quote}</span>
              </>
            )}
            <span className="ml-1.5 font-mono text-[11px] font-normal text-muted">{bot.timeframe}</span>
          </div>
          <div className="mt-0.5 text-[12px] text-muted">{t.bots.strategy[bot.strategy] ?? bot.strategy}</div>
        </div>
        {!p ? <Tag>{t.bots.waiting}</Tag> : p.side === "short" ? <Tag tone="down">{t.bots.inShort}</Tag> : <Tag tone="up">{t.bots.inTrade}</Tag>}
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <div className="text-[12px] text-muted">{t.bots.past}</div>
          <div className={cn("tabular text-[22px] font-semibold tracking-tight", tone(past?.cagr_pct))}>{pct(past?.cagr_pct, 1)}</div>
          <div className="text-[11.5px] text-muted">{t.bots.since}</div>
        </div>
        <div className="border-l border-line pl-3">
          <div className="text-[12px] text-muted">{t.bots.live}</div>
          <div className={cn("tabular text-[22px] font-semibold tracking-tight", traded ? tone(profit) : "text-muted")}>{pct(profit)}</div>
          <div className="tabular text-[11.5px] text-muted">{traded ? t.bots.virtual(usd0(equity(bot))) : t.bots.noTrade}</div>
        </div>
      </div>

      <dl className="grid grid-cols-2 gap-x-3 gap-y-1.5 border-t border-line pt-3 text-[12px]">
        {p ? (
          <>
            <dt className="text-muted">{t.bots.openTrade}</dt>
            <dd className={cn("tabular text-right font-semibold", tone(p.unrealized_pct))}>{pct(p.unrealized_pct)}</dd>
          </>
        ) : null}
        <dt className="text-muted">{t.bots.closed}</dt>
        <dd className="tabular text-right font-semibold">{bot.stats.trades}</dd>
        <dt className="text-muted">{t.bots.winRate}</dt>
        <dd className="tabular text-right font-semibold">
          {bot.stats.win_rate_pct == null ? <span className="font-normal text-faint">{t.bots.none}</span> : pct0(bot.stats.win_rate_pct)}
        </dd>
        <dt className="text-muted">{t.bots.lastTrade}</dt>
        <dd className="tabular text-right font-semibold" title={last ? new Date(last).toLocaleString(locale) : undefined}>
          {last ? ago(last) : <span className="font-normal text-faint">{t.bots.none}</span>}
        </dd>
        <dt className="text-muted">{t.bots.risk}</dt>
        <dd className="tabular text-right font-semibold">{bot.risk_per_trade_pct == null ? t.bots.allIn : t.percent(bot.risk_per_trade_pct.toLocaleString(locale))}</dd>
        <dt className="text-muted">{t.bots.price(base)}</dt>
        <dd className="tabular text-right">{money(bot.price)}</dd>
      </dl>
    </Frame>
  )
}
