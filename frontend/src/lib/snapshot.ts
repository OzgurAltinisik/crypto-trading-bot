// The copy of this site on Vercel has no server of its own: it shows what the bots sent last (cryptobot/publish.py) with live prices.
import { ApiError, type Overview } from "@/lib/api"
import { atPrice, type Charts, type State, unpackBacktest, unpackChart, working } from "@/lib/pack"
import { t } from "@/lib/text"

const MINUTE = 60_000

async function load<T>(url: string): Promise<T> {
  const r = await fetch(url)
  if (!r.ok) throw new ApiError(r.status, t.errors.offline)
  return r.json()
}

let state: { at: number; data: Promise<State> } | null = null
function getState(): Promise<State> {
  if (!state || Date.now() - state.at > MINUTE - 5000) {
    const data = load<State>("/veri/durum.json")
    state = { at: Date.now(), data }
    data.catch(() => (state = null))
  }
  return state.data
}

let charts: { saved: string; data: Promise<Charts> } | null = null
async function getCharts(): Promise<Charts> {
  const { saved } = await getState()
  if (charts?.saved !== saved) {
    const data = load<Charts>("/veri/grafik.json?v=" + encodeURIComponent(saved))
    charts = { saved, data }
    data.then(
      (c) => c.saved !== saved && setTimeout(() => (charts = null), MINUTE), // the new file is not everywhere yet
      () => (charts = null),
    )
  }
  return charts.data
}

async function prices(symbols: string[]): Promise<Record<string, { last: number; change: number }>> {
  const list = encodeURIComponent(JSON.stringify(symbols.map((s) => s.replace("/", ""))))
  const rows = await load<{ symbol: string; openPrice: string; lastPrice: string }[]>("https://data-api.binance.vision/api/v3/ticker/24hr?type=MINI&symbols=" + list)
  return Object.fromEntries(rows.map((r) => [r.symbol, { last: +r.lastPrice, change: (+r.lastPrice / +r.openPrice - 1) * 100 }]))
}

async function overview(): Promise<Overview> {
  const { overview: o, saved } = await getState()
  const live = await prices([...new Set(o.bots.map((b) => b.symbol))]).catch(() => null) // without them the prices of the last update stay
  return {
    ...o,
    engine: { heartbeat: saved, online: working(o.bots, Date.now()), copy: true },
    bots: o.bots.map((b) => {
      const p = live?.[b.symbol.replace("/", "")]
      return p ? atPrice(b, p.last, p.change) : b
    }),
  }
}

/** Answers the same addresses as the FastAPI server. */
export async function snapshot(path: string): Promise<unknown> {
  const url = new URL(path, location.origin)
  const bot = url.searchParams.get("bot_id")
  const [, id, part] = /^\/api\/bots\/([^/]+)\/(chart|backtest)$/.exec(url.pathname) ?? []
  if (id) {
    const c = await getCharts()
    const name = decodeURIComponent(id)
    if (!c.bots[name]) throw new ApiError(404, t.errors.noBot)
    return part === "chart" ? unpackChart(c, name, Number(url.searchParams.get("days") ?? 365)) : unpackBacktest(c, name)
  }
  switch (url.pathname) {
    case "/api/overview":
      return overview()
    case "/api/config":
      return { ...(await getState()).config, email_enabled: false } // e-mail sign-ups need the server
    case "/api/exams":
      return (await getCharts()).exams
    case "/api/trades":
      return (await getState()).trades.filter((t) => !bot || t.bot_id === bot)
    case "/api/signals":
      return (await getState()).signals[bot ?? ""] ?? []
  }
  throw new ApiError(404, t.errors.notHere)
}
