// The votes of "chart of the day" (/tahmin): will BTC be higher or lower 24 hours after tonight's daily close (00:00 UTC)?
// Only votes are kept here. What came true is read from Binance's daily candles by the page itself, so everyone can check it.
import { createHmac } from "node:crypto"

export type Side = "u" | "d" // up, down
/** Redis commands in, their answers out, in the same order (server/store.ts). */
export type Store = (commands: (string | number)[][]) => Promise<unknown[]>

const DAY = 86_400_000
const KEEP = 180 * 86_400 // seconds a player stays known after the last vote
const PER_ADDRESS = 8 // votes a day that count in the totals: fewer than a crowd (CROWD in src/lib/forecast.ts), so that nobody is one alone
/** Days since 1970 in UTC. A day's vote is about the candle of the day after it. */
export const dayOf = (now: number) => Math.floor(now / DAY)

/** The network a visitor comes from. A home gets a whole /64 of IPv6 addresses, so only that half counts. */
export function network(address: string): string {
  const a = address.trim().toLowerCase().replace(/^::ffff:(?=\d+\.)/, "")
  if (!a.includes(":")) return a
  const [head, tail] = a.split("::")
  const left = head ? head.split(":") : []
  const right = tail ? tail.split(":") : []
  const all = tail === undefined ? left : [...left, ...Array(Math.max(0, 8 - left.length - right.length)).fill("0"), ...right]
  return all.slice(0, 4).map((x) => x.replace(/^0+(?=.)/, "")).join(":")
}

/**
 * Keeps one visitor from using up the free commands of the store: so many questions a minute, an hour and a day.
 * In memory only, so it costs no commands itself; another copy of the function counts on its own.
 */
const LIMITS = [
  [60_000, 60],
  [3_600_000, 300],
  [86_400_000, 1000],
]
const ADDRESSES = 5000
const asked = new Map<string, { n: number; until: number }[]>()
function tooFast(who: string, now: number): boolean {
  const mine = asked.get(who) ?? LIMITS.map(() => ({ n: 0, until: 0 }))
  asked.delete(who) // and in again at the end: whoever has been quiet for longest is forgotten first
  if (asked.size >= ADDRESSES) asked.delete(asked.keys().next().value!)
  asked.set(who, mine)
  mine.forEach((w, i) => now >= w.until && Object.assign(w, { n: 0, until: now + LIMITS[i][0] }))
  if (mine.some((w, i) => w.n >= LIMITS[i][1])) return true
  for (const w of mine) w.n++
  return false
}

const reply = (body: unknown, status = 200, cache = "no-store") => Response.json(body, { status, headers: { "cache-control": cache } })
const refuse = (status: number, error: string) => reply({ error }, status)
const pair = (v: unknown): [number, number] => (v as (string | number | null)[]).map(Number) as [number, number]

/** GET: the counts of all days that are over. GET ?me: my vote today and today's counts, which nobody sees before voting. POST {day, side}.
 *  `space`: a preview of the site keeps its votes apart from the real ones in the same store. */
export async function votes(req: Request, store: Store | null, secret: string, now = Date.now(), space = "t"): Promise<Response> {
  if (!store) return refuse(503, "closed")
  const today = dayOf(now)
  const COUNTS = space + ":counts"
  // only the questions the page asks, letter by letter; anything else would get past the cache and cost commands
  const query = new URL(req.url).search
  const mine = query === "?me" || query === "?me="
  if (!mine && !(req.method === "GET" && [today - 1, today, today + 1].some((d) => query === "?day=" + d))) return refuse(400, "query")
  const from = network(req.headers.get("x-real-ip") ?? req.headers.get("x-forwarded-for")?.split(",")[0] ?? "")
  if (tooFast(from, now)) return refuse(429, "fast")
  try {
    if (!mine) {
      const [flat] = await store([["HGETALL", COUNTS]])
      const days: Record<string, [number, number]> = {}
      const list = flat as string[]
      for (let i = 0; i < list.length; i += 2) {
        const [day, side] = list[i].split(":")
        if (Number(day) < today) (days[day] ??= [0, 0])[side === "u" ? 0 : 1] = Number(list[i + 1])
      }
      return reply({ today, days }, 200, "public, max-age=0, s-maxage=300")
    }

    const id = req.headers.get("x-player") ?? ""
    if (!/^[0-9a-f]{32}$/.test(id)) return refuse(422, "player")
    const hide = (text: string) => createHmac("sha256", secret).update(text).digest("hex").slice(0, 24) // the store never sees ids or addresses
    const player = `${space}:p:` + hide(id)
    const counts = ["HMGET", COUNTS, `${today}:u`, `${today}:d`]
    if (req.method !== "POST") {
      const [side, n] = await store([["HGET", player, today], counts])
      return reply(side ? { today, side, counts: pair(n) } : { today, side: null })
    }

    const text = await req.text()
    let vote: { day?: unknown; side?: unknown } = {}
    try {
      vote = (text.length < 200 && JSON.parse(text)) || {}
    } catch {
      /* refused below */
    }
    if (vote.side !== "u" && vote.side !== "d") return refuse(422, "vote")
    if (vote.day !== today) return refuse(409, "over") // the page was left open over night
    const [first] = await store([["HSETNX", player, today, vote.side], ["EXPIRE", player, KEEP]])
    if (Number(first) === 1) {
      const address = `${space}:a:${today}:` + hide(today + from)
      const [seen] = await store([["INCR", address], ["EXPIRE", address, 90_000]])
      // whole mobile networks share an address: later votes from there stand for the player, but not in the totals
      if (Number(seen) <= PER_ADDRESS) await store([["HINCRBY", COUNTS, `${today}:${vote.side}`, 1]])
    }
    const [side, n] = await store([["HGET", player, today], counts]) // the first vote stands, whatever was sent now
    return reply({ today, side, counts: pair(n) })
  } catch (e) {
    console.error("votes:", e instanceof Error ? e.message : e)
    return refuse(503, "store")
  }
}
