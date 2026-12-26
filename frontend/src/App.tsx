import { ArrowRight, BellRing, LockKeyhole } from "lucide-react"
import React from "react"

import { SignalsPanel, TradesTable } from "@/components/activity"
import { BacktestPanel } from "@/components/backtest-panel"
import { BotCard } from "@/components/bot-card"
import { Frame, SectionTitle, Tag } from "@/components/frame"
import { Header, Logo } from "@/components/header"
import { HowItWorks } from "@/components/how-it-works"
import { PriceChart } from "@/components/price-chart"
import { SubscribeSection } from "@/components/subscribe"
import { useBacktestMetrics, usePoll, useScheme } from "@/hooks/use-data"
import { ApiError, DAILY, type Backtest, type Bot, type ChartData, type Overview, type Signal, type SiteConfig, type Trade } from "@/lib/api"
import { money, pct, pct0, tone, usd0, when } from "@/lib/format"
import { equity } from "@/lib/profit"
import { t } from "@/lib/text"
import { cn } from "@/lib/utils"

function Kpi({ label, value, sub, className }: { label: string; value: React.ReactNode; sub?: React.ReactNode; className?: string }) {
  return (
    <div className="border-line px-4 py-3 sm:px-5 [&:not(:first-child)]:border-l">
      <div className="font-mono text-[10.5px] tracking-[0.06em] text-faint">{label}</div>
      <div className={cn("tabular mt-1 text-xl font-semibold tracking-tight sm:text-2xl", className)}>{value}</div>
      {sub && <div className="mt-0.5 text-[12px] text-muted">{sub}</div>}
    </div>
  )
}

function Hero({ overview }: { overview: Overview | null }) {
  const bots = overview?.bots ?? []
  const open = bots.filter((b) => b.position).length
  const balance = bots.reduce((s, b) => s + equity(b), 0) // open trades at their current value
  const initial = bots.reduce((s, b) => s + b.initial_balance, 0)
  const trades = bots.reduce((s, b) => s + b.stats.trades, 0)
  const ret = initial ? (balance / initial - 1) * 100 : null
  return (
    <section className="pt-10 pb-8 sm:pt-14">
      <div className="mb-4 flex flex-wrap items-center gap-2">
        {t.hero.tags.map((x) => (
          <Tag key={x}>{x}</Tag>
        ))}
      </div>
      <h1 className="max-w-3xl text-[34px] leading-[1.06] font-medium tracking-[-0.03em] sm:text-[48px]">
        {t.hero.title}
        <span className="block text-faint">{t.hero.title2}</span>
      </h1>
      <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-muted">
        {t.hero.text}
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <a href="#bildirim" className="inline-flex items-center gap-2 bg-inv px-4 py-2.5 text-[14px] font-semibold text-inv-ink hover:opacity-90">
          <BellRing className="size-4" /> {t.nav.alerts}
        </a>
        <a href="#botlar" className="inline-flex items-center gap-2 border border-line-strong px-4 py-2.5 text-[14px] hover:border-ink">
          {t.hero.look}
        </a>
      </div>
      <Frame className="mt-8" innerClassName="grid grid-cols-2 lg:grid-cols-4 [&>*:nth-child(3)]:border-l-0 lg:[&>*:nth-child(3)]:border-l [&>*:nth-child(n+3)]:border-t lg:[&>*:nth-child(n+3)]:border-t-0">
        <Kpi label={t.hero.active} value={overview ? bots.length : "—"} sub={[...new Set(bots.map((b) => b.symbol.split("/")[0]))].join(" · ") || " "} />
        <Kpi label={t.hero.open} value={overview ? open : "—"} sub={open ? t.hero.inMarket : t.hero.allCash} />
        <Kpi label={t.hero.balance} value={overview ? usd0(balance) : "—"} sub={<span className={tone(ret)}>{t.hero.sinceStart(pct(ret, 2))}</span>} />
        <Kpi label={t.hero.closed} value={overview ? trades : "—"} sub={t.hero.live} />
      </Frame>
    </section>
  )
}

/** What a visitor can do here besides watching the bots. The menu is hidden on phones, so this is the way there. */
function TryYourself() {
  const items = [{ href: "/alistirma", ...t.tryIt.practice }, ...(DAILY ? [{ href: "/tahmin", ...t.tryIt.daily }] : [])]
  return (
    <section className="mb-10">
      <SectionTitle eyebrow={t.tryIt.eyebrow} title={t.tryIt.title} />
      <div className={cn("grid grid-cols-1 gap-4", items.length > 1 && "sm:grid-cols-2")}>
        {items.map((x) => (
          <a key={x.href} href={x.href} className="block text-ink no-underline">
            <Frame hover className="h-full" innerClassName="flex h-full flex-col gap-1.5 p-4 sm:p-5">
              <span className="flex items-center justify-between text-[16px] font-semibold tracking-tight">
                {x.title} <ArrowRight className="size-4 text-muted" />
              </span>
              <span className="text-[13.5px] leading-relaxed text-muted">{x.text}</span>
            </Frame>
          </a>
        ))}
      </div>
    </section>
  )
}

function PositionBar({ bot }: { bot: Bot }) {
  const p = bot.position
  if (!p) return null
  const short = p.side === "short"
  const size = p.qty != null ? (p.qty * p.entry_price) / bot.balance * 100 : 100
  const items: [string, React.ReactNode][] = [
    [t.chart.entry, money(p.entry_price)],
    [t.chart.stop, money(p.stop)],
    ...(p.take_profit ? ([[t.chart.target, money(p.take_profit)]] as [string, React.ReactNode][]) : []),
    [t.chart.size, pct0(size)],
    [t.chart.pnl, <span className={tone(p.unrealized_pct)}>{pct(p.unrealized_pct)}</span>],
  ]
  return (
    <div className={cn("mb-4 flex flex-wrap items-center gap-x-6 gap-y-2 border border-line px-3 py-2.5 text-[13px]", short ? "bg-down-bg" : "bg-up-bg")}>
      <Tag tone={short ? "down" : "up"}>
        {short ? t.chart.openShortPosition : t.chart.openPosition} · {when(p.entry_time)}
      </Tag>
      {items.map(([k, v]) => (
        <span key={k} className="text-muted">
          {k} <b className="tabular font-semibold text-ink">{v}</b>
        </span>
      ))}
    </div>
  )
}

const RANGES = [30, 90, 180, 365, 730]

function ChartSection({
  bot,
  chart,
  error,
  scheme,
  days,
  setDays,
}: {
  bot: Bot
  chart: ChartData | null
  error: Error | null
  scheme: string
  days: number
  setDays: (d: number) => void
}) {
  const legend = Object.keys(chart?.lines ?? {})
  return (
    <Frame innerClassName="p-4 sm:p-5" id="grafik">
      <SectionTitle
        eyebrow={t.bots.strategy[bot.strategy] ?? bot.id}
        title={`${bot.name ?? bot.symbol} · ${bot.timeframe}`}
        right={
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-muted">
            {legend.map((n) => (
              <span key={n} className="inline-flex items-center gap-1.5">
                <i className={cn("inline-block w-4 border-t", n.startsWith("Kanal") ? "border-dashed" : "border-solid border-t-2", n === "Kanal alt" || n === "EMA yavaş" ? "border-muted" : n === "EMA trend" ? "border-faint" : "border-ink")} />
                {t.chart.lines[n] ?? n}
              </span>
            ))}
            <span className="inline-flex items-center gap-1">
              <span className="text-up">▲</span>
              <span className="text-down">▼</span> {t.chart.liveTrade}
            </span>
            <span className="inline-flex items-center gap-1 text-faint">▲▼ <span className="text-muted">{t.nav.backtest}</span></span>
          </div>
        }
      />
      <div className="-mt-2 mb-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-[12.5px] text-muted">{t.bots.about[bot.strategy] ?? bot.description}</p>
        <div className="inline-flex border border-line bg-paper p-0.5" role="group" aria-label={t.chart.range}>
          {RANGES.map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => setDays(d)}
              aria-pressed={days === d}
              className={cn(
                "px-2.5 py-1 font-mono text-[11.5px] transition-colors",
                days === d ? "bg-inv text-inv-ink" : "text-muted hover:text-ink",
              )}
            >
              {t.chart.ranges[d]}
            </button>
          ))}
        </div>
      </div>
      <PositionBar bot={bot} />
      {error ? (
        <div className="grid h-[340px] place-items-center text-sm text-down sm:h-[440px]">{t.chart.failed}
          {error.message}</div>
      ) : (
        <div className="relative">
          {!chart && <div className="absolute inset-0 z-10 grid place-items-center text-sm text-muted">{t.loading}</div>}
          <PriceChart data={chart} scheme={scheme} fitKey={bot.id + ":" + days} />
        </div>
      )}
      <p className="mt-3 text-[12px] text-faint">
        {t.chart.note}
      </p>
    </Frame>
  )
}

function Locked() {
  return (
    <div className="grid min-h-screen place-items-center px-4">
      <Frame innerClassName="max-w-sm p-8 text-center">
        <LockKeyhole className="mx-auto mb-4 size-6" />
        <h1 className="text-xl font-semibold tracking-tight">{t.locked.title}</h1>
        <p className="mt-2 text-sm text-muted">{t.locked.text}</p>
      </Frame>
    </div>
  )
}

export default function App() {
  const scheme = useScheme()
  const overview = usePoll<Overview>("/api/overview", 30_000)
  const siteConfig = usePoll<SiteConfig>("/api/config", 0)
  const [selected, setSelected] = React.useState<string | null>(() => new URLSearchParams(location.search).get("bot"))
  const [days, setDays] = React.useState(365)
  const [tradeTab, setTradeTab] = React.useState<"live" | "backtest" | null>(null)
  const [onlySelected, setOnlySelected] = React.useState(false)
  const [updatedAt, setUpdatedAt] = React.useState<Date | null>(null)

  const bots = overview.data?.bots ?? []
  const bot = bots.find((b) => b.id === selected) ?? bots.find((b) => b.position) ?? bots[0] ?? null

  React.useEffect(() => {
    const d = overview.data
    if (d) setUpdatedAt(d.engine.copy && d.engine.heartbeat ? new Date(d.engine.heartbeat) : new Date())
  }, [overview.data])
  React.useEffect(() => {
    const on = () => setSelected(new URLSearchParams(location.search).get("bot"))
    window.addEventListener("popstate", on)
    return () => window.removeEventListener("popstate", on)
  }, [])

  const past = useBacktestMetrics(bots.map((b) => b.id))
  const id = bot ? encodeURIComponent(bot.id) : null
  const chart = usePoll<ChartData>(id && `/api/bots/${id}/chart?days=${days}`, 60_000)
  const bt = usePoll<Backtest>(id && `/api/bots/${id}/backtest`, 0)
  const signals = usePoll<Signal[]>(id && `/api/signals?bot_id=${id}&limit=20`, 60_000)
  const trades = usePoll<Trade[]>(onlySelected && id ? `/api/trades?bot_id=${id}&limit=100` : "/api/trades?limit=100", 60_000)

  const select = (botId: string) => {
    setSelected(botId)
    const url = new URL(location.href)
    url.searchParams.set("bot", botId)
    history.replaceState(null, "", url.pathname + url.search + url.hash)
    document.getElementById("grafik")?.scrollIntoView() // the chart is below the cards: without this a press seems to do nothing
  }

  if (overview.error instanceof ApiError && overview.error.status === 401) return <Locked />

  return (
    <>
      <Header overview={overview.data} error={overview.error} updatedAt={updatedAt} />
      <main className="mx-auto max-w-[1180px] px-4 pb-10 sm:px-6">
        <Hero overview={overview.data} />
        <TryYourself />

        <section id="botlar">
          <SectionTitle eyebrow={t.bots.eyebrow} title={t.bots.title} />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {overview.data
              ? bots.map((b) => <BotCard key={b.id} bot={b} past={past[b.id]} active={b.id === bot?.id} onSelect={() => select(b.id)} />)
              : Array.from({ length: 4 }, (_, i) => <Frame key={i} innerClassName="h-[214px] animate-pulse" children={null} />)}
          </div>
          <p className="mt-3 text-[12px] text-faint">
            {t.bots.note}
          </p>
        </section>

        {bot && (
          <div className="mt-8 grid grid-cols-1 gap-6">
            <div className="scroll-mt-20">
              <ChartSection bot={bot} chart={chart.data} error={chart.error} scheme={scheme} days={days} setDays={setDays} />
            </div>
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1.55fr_1fr]">
              <div className="scroll-mt-20">
                <BacktestPanel bt={bt.data} error={bt.error} scheme={scheme} />
              </div>
              <SignalsPanel signals={signals.data} backtestTrades={bt.data?.trades ?? []} />
            </div>
            <div className="scroll-mt-20">
              <TradesTable
                trades={trades.data}
                backtestTrades={bt.data?.trades ?? null}
                botId={bot.id}
                tab={tradeTab ?? ((trades.data?.length ?? 0) > 0 ? "live" : "backtest")}
                setTab={setTradeTab}
                onlySelected={onlySelected}
                setOnlySelected={setOnlySelected}
              />
            </div>
          </div>
        )}

        <div className="mt-12">
          <SubscribeSection config={siteConfig.data} defaultBot={bot?.id ?? null} />
        </div>
      </main>

      <HowItWorks bt={bt.data} botLabel={bot ? (bot.name ?? bot.symbol.split("/")[0] + (bot.strategy === "donchian" ? " Donchian" : " EMA")) : "BTC"} />

      <footer className="border-t border-line bg-paper">
        <div className="mx-auto flex max-w-[1180px] flex-col gap-3 px-4 py-6 text-[12.5px] text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span className="flex items-center gap-2 text-ink">
            <Logo className="size-4" /> <span className="font-semibold">Kripto Sinyal</span>
          </span>
          <span>
            {t.footer.text} ·{" "}
            <a href="/gizlilik" className="underline underline-offset-2 hover:text-ink">
              {t.footer.privacy}
            </a>
          </span>
        </div>
      </footer>
    </>
  )
}
