import type { Store } from "./votes.js"

/** Upstash Redis over HTTPS. Vercel's marketplace and Upstash itself name the two variables differently. */
export function upstash(env: Record<string, string | undefined>): { store: Store | null; secret: string } {
  const url = env.KV_REST_API_URL ?? env.UPSTASH_REDIS_REST_URL
  const token = env.KV_REST_API_TOKEN ?? env.UPSTASH_REDIS_REST_TOKEN
  if (!url || !token) return { store: null, secret: "" }
  const store: Store = async (commands) => {
    const r = await fetch(url.replace(/\/$/, "") + "/pipeline", {
      method: "POST",
      headers: { authorization: "Bearer " + token },
      body: JSON.stringify(commands),
      signal: AbortSignal.timeout(5000),
    })
    if (!r.ok) throw new Error("HTTP " + r.status)
    return ((await r.json()) as { result?: unknown; error?: string }[]).map((x) => {
      if (x.error) throw new Error(x.error)
      return x.result
    })
  }
  return { store, secret: token }
}

/** The handful of commands votes.ts uses, for tests and for `vite dev`. */
export function memory(data: Record<string, Record<string, string>> = {}, changed = () => {}): Store {
  const hash = (k: unknown) => (data[String(k)] ??= {})
  const add = (h: Record<string, string>, f: string, n: number) => Number((h[f] = String(Number(h[f] ?? 0) + n)))
  const run = ([name, key, ...a]: (string | number)[]): unknown => {
    const [f, v] = a.map(String)
    switch (name) {
      case "INCR":
        return add(hash(key), "", 1)
      case "EXPIRE":
        return 1
      case "HGETALL":
        return Object.entries(hash(key)).flat()
      case "HGET":
        return hash(key)[f] ?? null
      case "HMGET":
        return a.map((x) => hash(key)[String(x)] ?? null)
      case "HINCRBY":
        return add(hash(key), f, Number(v))
      case "HDEL": {
        const had = f in hash(key)
        delete hash(key)[f]
        return Number(had)
      }
      case "HSETNX":
        return f in hash(key) ? 0 : ((hash(key)[f] = v), 1)
    }
    throw new Error("unknown command " + name)
  }
  return async (commands) => {
    const out = commands.map(run)
    changed()
    return out
  }
}
