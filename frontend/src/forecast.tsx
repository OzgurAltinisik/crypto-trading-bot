import { ArrowDown, ArrowUp, Check, Minus, Share2, X } from "lucide-react"
import React from "react"

import { Frame, SectionTitle, Tag } from "@/components/frame"
import { PriceChart } from "@/components/price-chart"
import { usePoll, useScheme } from "@/hooks/use-data"
import type { Candle, ChartData, Overview, Trade } from "@/lib/api"
import { asVote, byLuck, type Counts, CROWD, DAY, dayOf, FIRST, majority, record, results, right, running, type Score, sideAt, streak, type Vote, type Votes } from "@/lib/forecast"
import { pct, tone } from "@/lib/format"
import { lang, locale } from "@/lib/lang"
import { t } from "@/lib/text"
import { cn } from "@/lib/utils"
import { Shell } from "@/pages"

const f = t.forecast
const AI = "btc_ai"
const PAST = 7 // settled questions in the list

async function klines(path: string): Promise<Candle[]> {
  const r = await fetch("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&" + path)
  if (!r.ok) throw new Error("HTTP " + r.status)
  return ((await r.json()) as (number | string)[][]).map((k) => ({ time: Number(k[0]) / 1000, open: Number(k[1]), high: Number(k[2]), low: Number(k[3]), close: Number(k[4]) }))
}
async function counts(path: string): Promise<{ days: Counts }> {
  const r = await fetch(path)
  if (!r.ok) throw new Error("HTTP " + r.status)
  return r.json()
}

// --- the player: a random number and the votes, kept in this browser only ---
type Player = { id: string; votes: Votes }
const KEY = "forecast"
let player: Player = { id: "", votes: {} }
try {
  const saved = JSON.parse(localStorage.getItem(KEY) ?? "null") as Player | null
  if (saved && /^[0-9a-f]{32}$/.test(saved.id) && saved.votes) player = saved
} catch {
  /* storage is blocked or broken: the votes last as long as the page is open */
}
function keep(votes: Votes) {
  player = { ...player, votes }
  try {
    localStorage.setItem(KEY, JSON.stringify(player))
  } catch {
    /* see above */
  }
}
function newId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("")
}

type Answer = { side: Vote | null; counts?: [number, number] }
async function ask(vote?: { day: number; side: Vote }): Promise<Answer> {
  if (!player.id) player = { ...player, id: newId() }
  const r = await fetch("/api/tahmin?me", {
    method: vote ? "POST" : "GET",
    headers: { "x-player": player.id, ...(vote && { "content-type": "application/json" }) },
    body: vote && JSON.stringify(vote),
    signal: AbortSignal.timeout(15_000),
  })
  if (!r.ok) throw new Error(r.status === 409 ? f.errors.over : r.status === 429 ? f.errors.many : f.errors.offline)
  return r.json()
}

/** My votes, and today's counts once I have voted. */
function useVote(today: number) {
  const [votes, setVotes] = React.useState(player.votes)
  const [crowd, setCrowd] = React.useState<[number, number] | null>(null)
  const [error, setError] = React.useState<string | null>(null)
  const [busy, setBusy] = React.useState(false)
  const take = (a: Answer) => {
    const { [today]: _, ...rest } = player.votes
    keep(a.side ? { ...rest, [today]: a.side } : rest) // what the server has counts
    setVotes(player.votes)
    setCrowd(a.counts ?? null)
  }
  React.useEffect(() => {
    setCrowd(null)
    setError(null)
    if (player.votes[today]) ask().then(take, () => {})
  }, [today])
  const vote = async (side: Vote) => {
    setBusy(true)
    setError(null)
    try {
      take(await ask({ day: today, side }))
    } catch (e) {
      setError(e instanceof Error && Object.values(f.errors).includes(e.message) ? e.message : f.errors.offline)
    } finally {
      setBusy(false)
    }
  }
  return { votes, crowd, error, busy, vote }
}

function useNow(everyMs: number) {
  const [now, setNow] = React.useState(Date.now)
  React.useEffect(() => {
    const i = setInterval(() => setNow(Date.now()), everyMs)
    return () => clearInterval(i)
  }, [everyMs])
  return now
}

const clock = (ms: number) => new Date(ms).toLocaleString(locale, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
const date = (ms: number) => new Date(ms).toLocaleDateString(locale, { day: "numeric", month: "short" })

function Way({ vote, className }: { vote: Vote; className?: string }) {
  const Icon = vote === "u" ? ArrowUp : ArrowDown
  return (
    <span className={cn("inline-flex items-center gap-1 font-semibold", vote === "u" ? "text-up" : "text-down", className)}>
      <Icon className="size-4" aria-hidden="true" /> {f.ways[vote]}
    </span>
  )
}

function VoteButton({ side, mine, busy, onClick }: { side: Vote; mine: Vote | undefined; busy: boolean; onClick: () => void }) {
  const Icon = side === "u" ? ArrowUp : ArrowDown
  const on = mine === side
  return (
    <button
      type="button"
      disabled={busy || !!mine}
      aria-pressed={on}
      onClick={onClick}
      className={cn(
        "inline-flex flex-1 items-center justify-center gap-2 border px-4 py-3.5 text-[16px] font-semibold transition-colors",
        on ? (side === "u" ? "border-up bg-up-bg text-up" : "border-down bg-down-bg text-down") : "border-line-strong",
        !mine && (side === "u" ? "text-up hover:bg-up-bg" : "text-down hover:bg-down-bg"),
        mine && !on && "text-faint",
        busy && "opacity-60",
      )}
    >
      <Icon className="size-5" aria-hidden="true" /> {f.ways[side]}
    </button>
  )
}

function Share({ side }: { side: Vote }) {
  const [copied, setCopied] = React.useState(false)
  const share = async () => {
    const url = `${location.origin}/tahmin?lang=${lang}`
    const text = f.shareText(f.ways[side])
    try {
      if (navigator.share) return await navigator.share({ text, url })
      await navigator.clipboard.writeText(text + " " + url)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      /* the visitor closed the share window */
    }
  }
  return (
    <button type="button" onClick={share} className="inline-flex items-center gap-1.5 border border-line-strong px-3 py-1.5 text-[13px] hover:border-ink">
      {copied ? <Check className="size-3.5" /> : <Share2 className="size-3.5" />} {copied ? f.copied : f.share}
    </button>
  )
}

/** What the others say. Hidden until I have voted, so that nobody just follows. */
function Others({ crowd, ai }: { crowd: [number, number] | null; ai: string }) {
  const all = crowd ? crowd[0] + crowd[1] : 0
  const up = all ? Math.round((crowd![0] / all) * 100) : 0
  return (
    <div className="mt-4 grid gap-4 border-t border-line pt-4 sm:grid-cols-2">
      <div>
        <div className="font-mono text-[10.5px] tracking-[0.06em] text-faint">{f.crowd}</div>
        {all ? (
          <>
            <div className="tabular mt-1.5 flex justify-between text-[13px]">
              <span className="text-up">{f.ways.u} {t.percent(String(up))}</span>
              <span className="text-down">{f.ways.d} {t.percent(String(100 - up))}</span>
            </div>
            <div className="mt-1.5 flex h-2 overflow-hidden bg-down" aria-hidden="true">
              <div className="bg-up" style={{ width: up + "%" }} />
            </div>
            <div className="mt-1.5 text-[12px] text-muted">{f.voters(all)}</div>
          </>
        ) : (
          <div className="mt-1 text-[13.5px] text-muted">…</div>
        )}
      </div>
      <div>
        <div className="font-mono text-[10.5px] tracking-[0.06em] text-faint">{f.ai}</div>
        <div className="mt-1.5 text-[13.5px]">{ai}</div>
      </div>
    </div>
  )
}

function ScoreBox({ label, score, coin }: { label: string; score?: Score; coin?: boolean }) {
  const value = coin ? 50 : score?.answers ? (score.right / score.answers) * 100 : null
  return (
    <div className="border border-line bg-paper p-3">
      <div className="font-mono text-[10.5px] tracking-[0.06em] text-faint">{label}</div>
      <div className="tabular mt-1 text-[22px] font-semibold tracking-tight">{value == null ? "—" : t.percent(String(Math.round(value)))}</div>
      <div className="tabular mt-0.5 text-[12px] text-muted">{coin ? f.expected : score?.answers ? f.of(score.right, score.answers) : f.noAnswer}</div>
    </div>
  )
}

function Mark({ vote, change }: { vote: Vote | null | undefined; change: number }) {
  if (!vote) return <Minus className="mx-auto size-4 text-faint" aria-label={f.noAnswer} />
  return right(vote, change) ? <Check className="mx-auto size-4 text-up" aria-label={f.right} /> : <X className="mx-auto size-4 text-down" aria-label={f.wrong} />
}

/** /tahmin: one question a day, the same for everyone. */
export function ForecastPage() {
  const scheme = useScheme()
  const now = useNow(10_000)
  const today = dayOf(now)
  const closes = (today + 1) * DAY
  const four = usePoll<Candle[]>("interval=4h&limit=180", 60_000, klines)
  const days = usePoll<Candle[]>(`interval=1d&limit=${Math.min(1000, Math.max(3, today - FIRST + 2))}`, 60_000, klines)
  const past = usePoll<{ days: Counts }>("/api/tahmin?day=" + today, 0, counts)
  const overview = usePoll<Overview>("/api/overview", 60_000)
  const trades = usePoll<Trade[]>("/api/trades?limit=100", 60_000)
  const { votes, crowd, error, busy, vote } = useVote(today)
  React.useEffect(() => {
    document.title = f.title + " · Kripto Sinyal"
  }, [])

  const chart = React.useMemo<ChartData | null>(() => four.data && { candles: four.data, lines: {}, markers: [], position: null }, [four.data])
  const settled = results(days.data ?? [], today)
  const live = running(days.data ?? [], today)
  const bot = overview.data?.bots.find((b) => b.id === AI)
  const aiAt = (day: number) => (bot && trades.data ? sideAt(bot, trades.data, (day + 1) * DAY) : null)
  const aiNow = !bot || !overview.data?.engine.online ? f.aiSays.unknown : f.aiSays[bot.position ? (bot.position.side ?? "long") : "none"]
  const crowdAt = (day: number) => majority(past.data?.days[day])
  const me = record((d) => votes[d], settled)
  const row = streak(votes, settled)
  const mine = votes[today] as Vote | undefined
  const before = votes[today - 1] as Vote | undefined
  const left = Math.max(0, closes - now)
  const list = Object.keys(settled).map(Number).sort((a, b) => b - a).slice(0, PAST)

  return (
    <Shell wide>
      <h1 className="text-[28px] leading-tight font-medium tracking-[-0.02em] sm:text-[36px]">
        {f.title} <span className="block text-faint">{f.title2}</span>
      </h1>
      <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-muted">{f.text}</p>

      <Frame className="mt-8" innerClassName="p-4 sm:p-5">
        <SectionTitle eyebrow={f.window(clock(closes), clock(closes + DAY))} title={f.question} right={<Tag>{f.closesIn(Math.floor(left / 3600_000), Math.floor(left / 60_000) % 60)}</Tag>} />
        {four.error && !chart ? (
          <div className="grid h-[260px] place-items-center text-sm text-down sm:h-[320px]">{f.noChart}</div>
        ) : (
          <div className="relative">
            {!chart && <div className="absolute inset-0 z-10 grid place-items-center text-sm text-muted">{t.loading}</div>}
            <PriceChart data={chart} scheme={scheme} fitKey="forecast" className="h-[260px] sm:h-[320px]" />
          </div>
        )}
        <p className="mt-2 text-[12px] text-faint">{f.note}</p>
        <div className="mt-4 flex gap-3">
          <VoteButton side="u" mine={mine} busy={busy} onClick={() => vote("u")} />
          <VoteButton side="d" mine={mine} busy={busy} onClick={() => vote("d")} />
        </div>
        <div aria-live="polite" className="mt-3 text-[13px]">
          {error ? <span className="text-down">{error}</span> : <span className="text-muted">{mine ? f.voted(clock(closes + DAY)) : f.hidden}</span>}
        </div>
        {mine && <Others crowd={crowd} ai={aiNow} />}
        {mine && (
          <div className="mt-4">
            <Share side={mine} />
          </div>
        )}
      </Frame>

      {today > FIRST && live != null && (
        <Frame className="mt-6" innerClassName="flex flex-wrap items-center justify-between gap-3 p-4 text-[14px] sm:p-5">
          <span className="text-muted">
            {f.yesterday} <b className={cn("tabular font-semibold", tone(live))}>{pct(live)}</b>
          </span>
          {before ? (
            <span className="inline-flex flex-wrap items-center gap-2">
              {f.youSaid} <Way vote={before} />
              <Tag tone={right(before, live) ? "up" : "down"}>{right(before, live) ? f.holds : f.fails}</Tag>
            </span>
          ) : (
            <span className="text-faint">{f.missed}</span>
          )}
        </Frame>
      )}

      <Frame className="mt-6" innerClassName="p-4 sm:p-5">
        <SectionTitle eyebrow={f.scoreEyebrow} title={f.score} />
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <ScoreBox label={f.you} score={me} />
          <ScoreBox label={f.crowd} score={record(crowdAt, settled)} />
          <ScoreBox label={f.ai} score={record((d) => asVote(aiAt(d)), settled)} />
          <ScoreBox label={f.coin} coin />
        </div>
        <p className="mt-3 text-[13px] leading-relaxed text-muted">
          {me.answers < 5 ? f.few(me.answers) : f.luck(Math.round(byLuck(me)))} {row >= 2 && f.streak(row)}
        </p>
      </Frame>

      {list.length > 0 && (
        <Frame className="mt-6" innerClassName="p-4 sm:p-5">
          <SectionTitle eyebrow={f.pastEyebrow} title={f.past} />
          <table className="w-full text-[13.5px]">
            <thead>
              <tr className="border-b border-line text-left font-mono text-[10.5px] tracking-[0.06em] text-faint">
                <th className="py-2 font-normal">{f.day}</th>
                <th className="py-2 text-right font-normal">{f.move}</th>
                {[f.you, f.crowd, f.ai].map((x) => (
                  <th key={x} className="w-[19%] py-2 text-center font-normal">{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.map((d) => (
                <tr key={d} className="border-b border-line last:border-0">
                  <td className="py-2.5">{date((d + 1) * DAY)}</td>
                  <td className={cn("tabular py-2.5 text-right font-semibold", tone(settled[d]))}>{pct(settled[d])}</td>
                  <td className="py-2.5"><Mark vote={votes[d]} change={settled[d]} /></td>
                  <td className="py-2.5"><Mark vote={crowdAt(d)} change={settled[d]} /></td>
                  <td className="py-2.5"><Mark vote={asVote(aiAt(d))} change={settled[d]} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Frame>
      )}

      <p className="mt-8 text-[12.5px] leading-relaxed text-muted">
        {f.foot(CROWD)}{" "}
        <a href="/gizlilik" className="underline underline-offset-2 hover:text-ink">{t.footer.privacy}</a>
      </p>
    </Shell>
  )
}
