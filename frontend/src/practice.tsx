import { ArrowDown, ArrowUp, Eraser, Minus, Pause, Play, SkipForward, StepForward, Trash2, TrendingUp } from "lucide-react"
import React from "react"

import { Frame, SectionTitle } from "@/components/frame"
import { type ChartHandle, PracticeChart, type Tool, type View } from "@/components/practice-chart"
import { useScheme } from "@/hooks/use-data"
import { money, num, tone, usd0 } from "@/lib/format"
import { locale } from "@/lib/lang"
import { atr, BAR, type Bar, coinToss, type Done, ENOUGH, LONGEST, type Order, type Outcome, PAST, pick, type Question, scaled, settle, START, summary, valid, WAIT, worth } from "@/lib/practice"
import { t } from "@/lib/text"
import { cn } from "@/lib/utils"
import { Shell } from "@/pages"

const p = t.practice
const R = (r: number) => (r >= 0.05 ? "+" : r <= -0.05 ? "−" : "") + num(Math.abs(r), 1) + "R"

// --- candles, straight from the exchange ---
async function klines(coin: string, interval: "4h" | "1m", from: number, limit: number): Promise<Bar[]> {
  const q = `symbol=${coin}USDT&interval=${interval}&startTime=${from * 1000}&limit=${limit}`
  for (let i = 0; ; i++) {
    try {
      const r = await fetch("https://data-api.binance.vision/api/v3/klines?" + q, { signal: AbortSignal.timeout(12_000) })
      if (!r.ok) throw new Error("HTTP " + r.status)
      return ((await r.json()) as (number | string)[][]).map((k) => ({ time: Number(k[0]) / 1000, open: Number(k[1]), high: Number(k[2]), low: Number(k[3]), close: Number(k[4]), volume: Number(k[5]) }))
    } catch (e) {
      if (i === 2) throw e
    }
  }
}

type Game = Question & { k: number; past: Bar[]; future: Bar[] }
async function load(q: Question): Promise<Game> {
  const [past, future] = await Promise.all([klines(q.coin, "4h", q.at - PAST * BAR, PAST), klines(q.coin, "4h", q.at, WAIT + LONGEST)])
  const before = past.filter((b) => b.time < q.at)
  if (before.length < 300 || future.length < LONGEST) throw new Error("short")
  const k = q.aim / before[before.length - 1].close
  return { ...q, k, past: before.map((b) => scaled(b, k)), future: future.map((b) => scaled(b, k)) }
}

// --- what this browser remembers: finished trades and the one that is running ---
type Trade = { order: Order; from: number } // `from`: candles that had passed when it began
type Running = Question & Trade & { shown: number }
const KEY = "practice"
let memory: { done: Done[]; running: Running | null } = { done: [], running: null }
try {
  const saved = JSON.parse(localStorage.getItem(KEY) ?? "null")
  if (Array.isArray(saved?.done)) memory = { done: saved.done, running: saved.running ?? null }
} catch {
  /* storage is blocked or broken: the score lasts as long as the page is open */
}
function remember(part: Partial<typeof memory>) {
  memory = { ...memory, ...part }
  try {
    localStorage.setItem(KEY, JSON.stringify(memory))
  } catch {
    /* see above */
  }
}

function Button({ children, onClick, main = false, disabled = false, className }: { children: React.ReactNode; onClick: () => void; main?: boolean; disabled?: boolean; className?: string }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={cn("inline-flex items-center justify-center gap-2 border px-3 py-2.5 text-[14px] font-medium transition-colors disabled:opacity-40", main ? "border-inv bg-inv text-inv-ink hover:opacity-90" : "border-line-strong hover:border-ink", className)}
    >
      {children}
    </button>
  )
}

/** A price one can type; it follows the line on the chart unless one is typing. */
function Price({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) {
  const [text, setText] = React.useState<string | null>(null)
  return (
    <label className="flex items-center justify-between gap-3 text-[13.5px]">
      <span className="text-muted">{label}</span>
      <input
        inputMode="decimal"
        value={text ?? value.toFixed(1)}
        onFocus={(e) => (setText(value.toFixed(1)), e.target.select())}
        onBlur={() => setText(null)}
        onChange={(e) => {
          setText(e.target.value)
          const v = Number(e.target.value.replace(",", "."))
          if (v > 0) onChange(v)
        }}
        className="tabular w-32 border border-line-strong bg-paper px-2.5 py-1.5 text-right text-[14px] outline-none focus:border-ink"
      />
    </label>
  )
}

const TOOLS: [Tool, React.ComponentType<{ className?: string }>, string][] = [
  ["horizontalStraightLine", Minus, p.tools.line],
  ["segment", TrendingUp, p.tools.trend],
  ["fibonacciLine", Fib, p.tools.fib],
]
function Fib({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d="M3 4h18M3 10h18M3 14h18M3 20h18" />
    </svg>
  )
}

function lasted(seconds: number) {
  const hours = Math.max(4, Math.round(seconds / 3600))
  return hours < 48 ? p.hours(hours) : p.days(Math.round(hours / 24))
}

function Box({ label, value, sub, className }: { label: string; value: string; sub: string; className?: string }) {
  return (
    <div className="border border-line bg-paper p-3">
      <div className="font-mono text-[10.5px] tracking-[0.06em] text-faint">{label}</div>
      <div className={cn("tabular mt-1 text-[22px] font-semibold tracking-tight", className)}>{value}</div>
      <div className="tabular mt-0.5 text-[12px] text-muted">{sub}</div>
    </div>
  )
}

function ScoreCard({ done, reset }: { done: Done[]; reset: () => void }) {
  const s = summary(done)
  return (
    <Frame className="mt-6" innerClassName="p-4 sm:p-5">
      <SectionTitle
        eyebrow={p.scoreEyebrow}
        title={p.score}
        right={
          done.length > 0 && (
            <button type="button" onClick={() => window.confirm(p.resetAsk) && reset()} className="text-[12.5px] text-muted underline underline-offset-2 hover:text-ink">
              {p.reset}
            </button>
          )
        }
      />
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Box label={p.balance} value={usd0(s.balance)} sub={p.balanceSub(usd0(START))} className={tone(Math.round(s.balance) - START)} />
        <Box label={p.trades} value={String(s.trades)} sub={p.ofEnough(ENOUGH)} />
        <Box label={p.wins} value={s.trades ? t.percent(String(Math.round((s.wins / s.trades) * 100))) : "—"} sub={p.winsOf(s.wins, s.trades)} />
        <Box label={p.mean} value={s.trades ? R(s.mean) : "—"} sub={s.trades ? p.toss(R(s.toss)) : p.tossNone} className={s.trades ? tone(s.mean) : undefined} />
      </div>
      <p className="mt-3 text-[13px] leading-relaxed text-muted">{s.verdict === "early" ? p.verdict.early(ENOUGH - s.trades) : p.verdict[s.verdict]}</p>
    </Frame>
  )
}

/** /alistirma: trade a chart from the past without knowing which one it is. */
export function PracticePage() {
  const scheme = useScheme()
  const chart = React.useRef<ChartHandle>(null)
  const [game, setGame] = React.useState<Game | null>(null)
  const [failed, setFailed] = React.useState(false)
  const [shown, setShown] = React.useState(0) // candles after the question that can be seen
  const [view, setView] = React.useState<View>("4h")
  const [draft, setDraft] = React.useState<Order | null>(null)
  const [trade, setTrade] = React.useState<Trade | null>(null)
  const [result, setResult] = React.useState<(Outcome & { toss: number | null }) | null>(null)
  const [done, setDone] = React.useState(memory.done)
  const [playing, setPlaying] = React.useState(false)
  const busy = React.useRef(false)
  const stopped = React.useRef(true)
  const turn = React.useRef(0) // an answer for a chart that is gone must not touch the new one

  const open = React.useCallback(async (from?: Running) => {
    const mine = ++turn.current
    stopped.current = true
    setPlaying(false)
    setFailed(false)
    setGame(null)
    setDraft(null)
    setTrade(null)
    setResult(null)
    for (let i = 0; i < 3; i++) {
      try {
        const g = await load(from ?? pick(Math.random, Date.now()))
        if (mine !== turn.current) return
        setShown(from?.shown ?? 0)
        setTrade(from ? { order: from.order, from: from.from } : null)
        setGame(g)
        return
      } catch {
        if (mine !== turn.current) return
      }
    }
    setFailed(true)
  }, [])
  React.useEffect(() => {
    document.title = p.title + " · Kripto Sinyal"
    void open(memory.running ?? undefined)
    return () => {
      turn.current++
      stopped.current = true
    }
  }, [open])

  const bars = React.useMemo(() => (game ? [...game.past, ...game.future.slice(0, shown)] : []), [game, shown])
  const price = bars.length ? bars[bars.length - 1].close : 0
  const time = game ? game.at + shown * BAR : 0

  const finer = (g: Game) => async (from: number) => (await klines(g.coin, "1m", from, 240)).map((b) => scaled(b, g.k))
  async function finish(g: Game, tr: Trade, out: Outcome) {
    const mine = turn.current
    stopped.current = true
    setPlaying(false)
    setResult({ ...out, toss: null })
    const toss = await coinToss(tr.order, g.future.slice(tr.from), finer(g))
    remember({ running: null, done: [...memory.done, { coin: g.coin, at: g.at + tr.from * BAR, way: tr.order.way, r: out.r, why: out.why, toss }] })
    setDone(memory.done)
    if (mine === turn.current) setResult({ ...out, toss })
  }

  /** Shows the next candle; false when there is nothing more to wait for. */
  async function step(g: Game, tr: Trade | null, at: number): Promise<boolean> {
    const b = g.future[at]
    const mine = turn.current
    const out = tr && (await settle(tr.order, b, finer(g)))
    if (mine !== turn.current) return false
    chart.current?.push(b)
    setShown(at + 1)
    if (!tr) return true
    remember({ running: { coin: g.coin, at: g.at, aim: g.aim, ...tr, shown: at + 1 } })
    if (out) void finish(g, tr, out)
    else if (at + 1 - tr.from >= LONGEST) void finish(g, tr, { why: "time", r: worth(tr.order, b.close), at: b.time + BAR })
    else return true
    return false
  }
  async function one() {
    if (!game || busy.current) return
    busy.current = true
    await step(game, trade, shown)
    busy.current = false
  }
  async function run() {
    if (!game || !trade || busy.current) return
    busy.current = true
    stopped.current = false
    setPlaying(true)
    for (let at = shown; !stopped.current && (await step(game, trade, at)); at++) await new Promise((r) => setTimeout(r, 90))
    busy.current = false
    setPlaying(false)
  }
  const pause = () => {
    stopped.current = true
    setPlaying(false)
  }

  function choose(way: 1 | -1) {
    const far = 1.5 * atr(bars)
    setDraft({ way, entry: price, stop: price - way * far, target: price + way * 2 * far })
  }
  function enter() {
    if (!game || !draft || !valid(draft)) return
    const tr = { order: draft, from: shown }
    remember({ running: { coin: game.coin, at: game.at, aim: game.aim, ...tr, shown } })
    setTrade(tr)
    setDraft(null)
  }

  const order = draft ?? trade?.order ?? null
  const live = trade && !result ? worth(trade.order, price) : null
  const risk = draft ? Math.abs(draft.entry - draft.stop) : 0
  const marks = game && trade && result
    ? [
        { time: game.at + (trade.from - 1) * BAR, price: trade.order.entry, text: p.levels.entry },
        { time: result.at - (result.why === "target" || result.why === "stop" ? 0 : BAR), price: result.why === "target" ? trade.order.target : result.why === "stop" ? trade.order.stop : price, text: p.exit },
      ]
    : []

  return (
    <Shell wide="full">
      <h1 className="-mt-3 text-[24px] leading-tight font-medium tracking-[-0.02em] sm:text-[28px]">
        {p.title} <span className="text-faint">{p.title2}</span>
      </h1>
      <p className="mt-2 max-w-3xl text-[14px] leading-relaxed text-muted">{p.text}</p>

      <Frame className="mt-5" innerClassName="grid lg:grid-cols-[1fr_300px]">
        <div className="min-w-0 p-3 sm:p-4">
          <div className="mb-3 flex flex-wrap items-center gap-1.5 sm:gap-2">
            <div className="inline-flex border border-line bg-paper p-0.5" role="group" aria-label={p.candles}>
              {(["4h", "1d"] as const).map((v) => (
                <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)} className={cn("px-2 py-1 font-mono text-[11.5px] sm:px-2.5", view === v ? "bg-inv text-inv-ink" : "text-muted hover:text-ink")}>
                  {p.views[v]}
                </button>
              ))}
            </div>
            {TOOLS.map(([name, Icon, label]) => (
              <button key={name} type="button" title={label} aria-label={label} onClick={() => chart.current?.draw(name)} className="inline-flex items-center gap-1.5 border border-line p-1.5 text-[12px] sm:px-2 text-muted hover:border-line-strong hover:text-ink">
                <Icon className="size-3.5" /> <span className="hidden sm:inline">{label}</span>
              </button>
            ))}
            <button type="button" title={p.tools.last} aria-label={p.tools.last} onClick={() => chart.current?.remove(false)} className="inline-flex border border-line p-1.5 text-muted sm:p-2 hover:border-line-strong hover:text-ink">
              <Eraser className="size-3.5" />
            </button>
            <button type="button" title={p.tools.all} aria-label={p.tools.all} onClick={() => chart.current?.remove(true)} className="inline-flex border border-line p-1.5 text-muted sm:p-2 hover:border-line-strong hover:text-ink">
              <Trash2 className="size-3.5" />
            </button>
          </div>
          {game ? (
            <PracticeChart
              key={scheme}
              ref={chart}
              id={game.coin + game.at}
              at={game.at}
              bars={bars}
              view={view}
              open={!!result}
              order={order}
              movable={!!draft}
              marks={marks}
              onLevel={(name, v) => setDraft((d) => d && { ...d, [name]: v })}
            />
          ) : (
            <div className="grid h-[340px] place-items-center text-center text-sm text-muted sm:h-[440px]">
              {failed ? (
                <span>
                  {p.failed} <Button className="mt-3" onClick={() => void open(memory.running ?? undefined)}>{p.again}</Button>
                </span>
              ) : (
                t.loading
              )}
            </div>
          )}
        </div>

        <div className="flex flex-col gap-3 border-t border-line p-4 lg:border-t-0 lg:border-l">
          <span className="sr-only" aria-live="polite">{result ? `${p.why[result.why]} ${R(result.r)}` : ""}</span>
          {!game ? null : result && trade ? (
            <>
              <div className="font-mono text-[11px] tracking-[0.06em] text-faint">{p.over}</div>
              <div className={cn("tabular text-[40px] leading-none font-semibold tracking-tight", tone(result.r))}>{R(result.r)}</div>
              <p className="text-[14px]">
                {p.why[result.why]} {p.lasted(lasted(result.at + (result.why === "target" || result.why === "stop" ? BAR : 0) - (game.at + trade.from * BAR)))}
              </p>
              <p className="text-[13px] text-muted">
                {p.reveal(game.coin, new Date((game.at + trade.from * BAR) * 1000).toLocaleDateString(locale, { day: "numeric", month: "long", year: "numeric" }), money(trade.order.entry / game.k))}
              </p>
              <p className="text-[13px] text-muted">{result.toss == null ? t.computing : p.tossHere(R(result.toss))}</p>
              <Button main disabled={result.toss == null} onClick={() => void open()} className="mt-1">
                <SkipForward className="size-4" /> {p.next}
              </Button>
            </>
          ) : trade ? (
            <>
              <div className="font-mono text-[11px] tracking-[0.06em] text-faint">{p.running(p.ways[trade.order.way === 1 ? "long" : "short"])}</div>
              <div className={cn("tabular text-[40px] leading-none font-semibold tracking-tight", tone(live))}>{R(live ?? 0)}</div>
              <p className="text-[13px] text-muted">{shown > trade.from ? p.since(lasted((shown - trade.from) * BAR)) : p.justNow}</p>
              <Button main onClick={() => (playing ? pause() : void run())}>
                {playing ? <Pause className="size-4" /> : <Play className="size-4" />} {playing ? p.pause : p.play}
              </Button>
              <Button disabled={playing} onClick={() => void one()}>
                <StepForward className="size-4" /> {p.one}
              </Button>
              <Button disabled={playing} onClick={() => !busy.current && void finish(game, trade, { why: "closed", r: worth(trade.order, price), at: time })}>
                {p.close}
              </Button>
            </>
          ) : draft ? (
            <>
              <h2 className="text-[17px] font-semibold tracking-tight">{p.orderTitle(p.ways[draft.way === 1 ? "long" : "short"])}</h2>
              <p className="text-[13px] text-muted">{p.drag}</p>
              <div className="flex items-center justify-between text-[13.5px]">
                <span className="text-muted">{p.levels.entry}</span>
                <span className="tabular px-2.5">{draft.entry.toFixed(1)}</span>
              </div>
              <Price label={p.levels.stop} value={draft.stop} onChange={(stop) => setDraft({ ...draft, stop })} />
              <Price label={p.levels.target} value={draft.target} onChange={(target) => setDraft({ ...draft, target })} />
              {valid(draft) ? (
                <p className="text-[13px] text-muted">{p.ratio(t.percent(num((risk / draft.entry) * 100, 1)), num(Math.abs(draft.target - draft.entry) / risk, 1))}</p>
              ) : (
                <p className="text-[13px] text-down">{draft.way === 1 ? p.wrongLong : p.wrongShort}</p>
              )}
              <div className="grid grid-cols-2 gap-2">
                <Button onClick={() => setDraft(null)}>{p.cancel}</Button>
                <Button main disabled={!valid(draft)} onClick={enter}>{p.enter}</Button>
              </div>
            </>
          ) : (
            <>
              <h2 className="text-[17px] font-semibold tracking-tight">{p.ask}</h2>
              <p className="text-[13px] leading-relaxed text-muted">{p.askText}</p>
              <div className="grid grid-cols-2 gap-2">
                <Button onClick={() => choose(1)} className="text-up">
                  <ArrowUp className="size-4" /> {p.ways.long}
                </Button>
                <Button onClick={() => choose(-1)} className="text-down">
                  <ArrowDown className="size-4" /> {p.ways.short}
                </Button>
              </div>
              <Button disabled={shown >= WAIT} onClick={() => void one()}>
                <StepForward className="size-4" /> {p.wait}
              </Button>
              <Button onClick={() => void open()}>
                <SkipForward className="size-4" /> {p.skip}
              </Button>
            </>
          )}
        </div>
      </Frame>

      <ScoreCard
        done={done}
        reset={() => {
          remember({ done: [] })
          setDone([])
        }}
      />
      <p className="mt-8 text-[12.5px] leading-relaxed text-muted">{p.foot}</p>
    </Shell>
  )
}
