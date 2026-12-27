import assert from "node:assert/strict"
import { test } from "node:test"

import { memory, upstash } from "../server/store.ts"
import { CROWD } from "../src/lib/forecast.ts"
import { dayOf, network, votes } from "../server/votes.ts"

const NOON = Date.UTC(2027, 0, 5, 12)
const DAY = 86_400_000
const today = dayOf(NOON)
const id = (n: number) => n.toString(16).padStart(32, "0")

let sites = 0
function site() {
  const home = `10.0.0.${++sites}` // the function remembers addresses between requests, so every test gets its own
  const data: Record<string, Record<string, string>> = {}
  const store = memory(data)
  const call = async (path: string, init: { player?: number; ip?: string; body?: unknown; now?: number } = {}) => {
    const req = new Request("https://x.app/api/tahmin" + path, {
      method: "body" in init ? "POST" : "GET",
      headers: { "x-real-ip": init.ip ?? home, ...(init.player !== undefined && { "x-player": id(init.player) }) },
      ...("body" in init && { body: typeof init.body === "string" ? init.body : JSON.stringify(init.body) }),
    })
    const r = await votes(req, store, "secret", init.now ?? NOON)
    const answer = (await r.json()) as { today?: number; days?: unknown; side?: string | null; counts?: number[]; error?: string }
    return { status: r.status, cache: r.headers.get("cache-control"), ...answer }
  }
  return { data, call }
}

test("one vote a day and player, the first one stands", async () => {
  const { call } = site()
  const first = await call("?me", { player: 1, body: { day: today, side: "u" } })
  assert.deepEqual([first.status, first.side, first.counts], [200, "u", [1, 0]])
  const again = await call("?me", { player: 1, body: { day: today, side: "d" } })
  assert.deepEqual([again.side, again.counts], ["u", [1, 0]])
  await call("?me", { player: 2, body: { day: today, side: "d" } })
  assert.deepEqual((await call("?me", { player: 1 })).counts, [1, 1])
  const tomorrow = await call("?me", { player: 1, body: { day: today + 1, side: "d" }, now: NOON + DAY })
  assert.deepEqual([tomorrow.side, tomorrow.counts], ["d", [0, 1]])
})

test("today's counts stay hidden until one has voted, past days are open to all", async () => {
  const { call } = site()
  await call("?me", { player: 1, body: { day: today, side: "u" } })
  const all = await call("?day=" + today)
  assert.deepEqual([all.today, all.days], [today, {}])
  assert.match(String(all.cache), /s-maxage/)
  const stranger = await call("?me", { player: 9 })
  assert.deepEqual([stranger.side, stranger.counts, stranger.cache], [null, undefined, "no-store"])
  assert.deepEqual((await call("?day=" + (today + 1), { now: NOON + DAY })).days, { [today]: [1, 0] })
})

test("a question closes at midnight UTC and none can be answered ahead", async () => {
  const { call, data } = site()
  const midnight = (today + 1) * DAY
  assert.equal((await call("?me", { player: 1, body: { day: today, side: "u" }, now: midnight - 1 })).status, 200)
  assert.equal((await call("?me", { player: 2, body: { day: today, side: "u" }, now: midnight })).status, 409)
  assert.equal((await call("?me", { player: 2, body: { day: today + 1, side: "u" } })).status, 409)
  assert.deepEqual(data["t:counts"], { [today + ":u"]: "1" })
})

test("nonsense is refused and changes nothing", async () => {
  const { call, data } = site()
  for (const body of ["", "{", "null", "[]", { day: today }, { day: today, side: "up" }, { day: String(today), side: "u" }, { side: "u" }, "x".repeat(5000)])
    assert.ok([409, 422].includes((await call("?me", { player: 1, body })).status), JSON.stringify(body).slice(0, 40))
  assert.equal((await call("?me", { body: { day: today, side: "u" } })).status, 422) // no player
  assert.equal((await call("?me")).status, 422)
  assert.equal(data["t:counts"], undefined)
})

test("one connection cannot flood the vote, and gets a new allowance the next day", async () => {
  const { call } = site()
  const codes: number[] = []
  for (let i = 0; i < 32; i++) codes.push((await call("?me", { player: i, body: { day: today, side: "u" } })).status)
  const taken = codes.filter((c) => c === 200).length
  assert.ok(taken < CROWD, "one connection alone must not look like a crowd")
  assert.deepEqual([codes.lastIndexOf(200), codes.at(-1)], [taken - 1, 429])
  assert.deepEqual((await call("?me", { player: 0 })).counts, [taken, 0])
  assert.equal((await call("?me", { player: 31 })).side, null) // a refused vote leaves no trace
  assert.equal((await call("?me", { player: 0, body: { day: today, side: "d" } })).side, "u") // who has voted is not locked out
  assert.equal((await call("?me", { player: 40, ip: "2.2.2.2", body: { day: today, side: "u" } })).status, 200)
  assert.equal((await call("?me", { player: 41, body: { day: today + 1, side: "u" }, now: NOON + DAY })).status, 200)
})

test("asking again does not use up the votes of a shared connection", async () => {
  const { call } = site()
  for (let i = 0; i < 30; i++) await call("?me", { player: 1, body: { day: today, side: "u" } })
  assert.equal((await call("?me", { player: 2, body: { day: today, side: "u" } })).status, 200)
})

test("a home with IPv6 counts as one connection", async () => {
  assert.equal(network("2001:db8:0:12::1"), network("2001:0DB8:0000:0012:ffff:1:2:3"))
  assert.notEqual(network("2001:db8:0:12::1"), network("2001:db8:0:13::1"))
  assert.deepEqual([network("::ffff:1.2.3.4"), network(" 1.2.3.4 "), network("::1"), network("")], ["1.2.3.4", "1.2.3.4", "0:0:0:0", ""])
  const { call } = site()
  let taken = 0
  for (let i = 0; i < 40; i++) taken += Number((await call("?me", { player: i, ip: "2001:db8:7:7::" + i.toString(16), body: { day: today, side: "u" } })).status === 200)
  assert.ok(taken < CROWD)
})

test("junk costs no command, and nobody can ask without end", async () => {
  let commands = 0
  const real = memory()
  const ask = (path: string, ip: string, method = "GET", now = NOON) =>
    votes(new Request("https://x.app/api/tahmin" + path, { method, headers: { "x-real-ip": ip, "x-player": id(1) } }), (c) => ((commands += c.length), real(c)), "s", now)
  for (const path of ["", "?junk=1", "?day=1", "?day=" + (today + 2), `?day=${today}&x=1`, "?day=0" + today, "?me&x=2", "?me=1", "?me&me", "?day=1e4"])
    assert.equal((await ask(path, "198.51.100.1")).status, 400, path)
  for (const method of ["PUT", "DELETE", "HEAD"]) assert.equal((await ask("?day=" + today, "198.51.100.1", method)).status, 400, method)
  assert.equal(commands, 0)
  for (const day of [today - 1, today, today + 1]) assert.equal((await ask("?day=" + day, "198.51.100.1")).status, 200) // a clock may be wrong
  commands = 0
  for (let i = 0; i < 500; i++) await ask("?me", "198.51.100.2")
  assert.ok(commands <= 120, String(commands))
  assert.equal((await ask("?me", "198.51.100.2")).status, 429)
  assert.equal((await ask("?me", "198.51.100.3")).status, 200)
  assert.equal((await ask("?me", "198.51.100.2", "GET", NOON + 61_000)).status, 200)
})

test("votes of a preview do not mix with the real ones", async () => {
  const data: Record<string, Record<string, string>> = {}
  const vote = (space?: string) => votes(new Request("https://x.app/api/tahmin?me", { method: "POST", headers: { "x-player": id(1) }, body: JSON.stringify({ day: today, side: "u" }) }), memory(data), "s", NOON, space)
  for (const space of ["preview", "preview", undefined]) assert.deepEqual(((await (await vote(space)).json()) as { counts: number[] }).counts, [1, 0])
  assert.deepEqual([data["t:counts"], data["preview:counts"]], [{ [today + ":u"]: "1" }, { [today + ":u"]: "1" }])
})

test("neither the player's number nor the address is stored", async () => {
  const { call, data } = site()
  await call("?me", { player: 0xabcdef, ip: "203.0.113.7", body: { day: today, side: "u" } })
  const all = JSON.stringify(data)
  assert.ok(!all.includes("abcdef") && !all.includes("203.0.113.7") && Object.keys(data).length === 3)
})

test("without a store the game is closed, a broken one gives an error and no crash", async () => {
  const req = () => new Request("https://x.app/api/tahmin?day=" + dayOf(Date.now()))
  assert.equal((await votes(req(), null, "")).status, 503)
  const quiet = console.error
  console.error = () => {}
  assert.equal((await votes(req(), async () => Promise.reject(new Error("down")), "s")).status, 503)
  console.error = quiet
  assert.equal(upstash({}).store, null)
})

test("commands go to Upstash as one pipeline, an error in it is not taken for an answer", async () => {
  const real = globalThis.fetch
  let sent: [string, RequestInit] | null = null
  let answer: unknown = [{ result: 1 }, { result: ["a", "b"] }]
  globalThis.fetch = (async (u: string, i: RequestInit) => ((sent = [u, i]), Response.json(answer))) as typeof fetch
  const { store, secret } = upstash({ KV_REST_API_URL: "https://db.upstash.io/", KV_REST_API_TOKEN: "tok" })
  assert.deepEqual(await store!([["INCR", "x"], ["HGETALL", "y"]]), [1, ["a", "b"]])
  assert.deepEqual([sent![0], sent![1].body, (sent![1].headers as Record<string, string>).authorization, secret], ["https://db.upstash.io/pipeline", '[["INCR","x"],["HGETALL","y"]]', "Bearer tok", "tok"])
  answer = [{ error: "ERR max requests limit exceeded" }]
  await assert.rejects(store!([["INCR", "x"]]), /limit/)
  globalThis.fetch = real
})
