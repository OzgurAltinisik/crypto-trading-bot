import React from "react"

import { api, ApiError, type Backtest, type Metrics } from "@/lib/api"

/** Fetch `path` now and every `everyMs` (paused while the tab is hidden). `get` must be the same function on every call. */
export function usePoll<T>(path: string | null, everyMs: number, get: (path: string) => Promise<T> = api) {
  const [data, setData] = React.useState<T | null>(null)
  const [error, setError] = React.useState<ApiError | Error | null>(null)
  const [loading, setLoading] = React.useState(false)

  React.useEffect(() => {
    if (!path) return
    let alive = true
    const load = async () => {
      if (document.hidden) return
      setLoading(true)
      try {
        const d = await get(path)
        if (alive) {
          setData(d)
          setError(null)
        }
      } catch (e) {
        if (alive) setError(e as Error)
      } finally {
        if (alive) setLoading(false)
      }
    }
    setData(null)
    load()
    const t = everyMs > 0 ? setInterval(load, everyMs) : undefined
    const onVisible = () => !document.hidden && load()
    document.addEventListener("visibilitychange", onVisible)
    return () => {
      alive = false
      if (t) clearInterval(t)
      document.removeEventListener("visibilitychange", onVisible)
    }
  }, [path, everyMs])

  return { data, error, loading }
}

/** Backtest results of all bots, for their cards. One that fails is simply missing. */
export function useBacktestMetrics(ids: string[]) {
  const [all, setAll] = React.useState<Record<string, Metrics>>({})
  const key = ids.join(" ")
  React.useEffect(() => {
    let alive = true
    for (const id of key ? key.split(" ") : [])
      api<Backtest>(`/api/bots/${encodeURIComponent(id)}/backtest`)
        .then((b) => alive && setAll((a) => ({ ...a, [id]: b.metrics })))
        .catch(() => {})
    return () => {
      alive = false
    }
  }, [key])
  return all
}

/** "dark" | "light", following the OS setting. */
export function useScheme() {
  const q = "(prefers-color-scheme: dark)"
  const [dark, setDark] = React.useState(() => window.matchMedia(q).matches)
  React.useEffect(() => {
    const m = window.matchMedia(q)
    const on = () => setDark(m.matches)
    m.addEventListener("change", on)
    return () => m.removeEventListener("change", on)
  }, [])
  return dark ? "dark" : "light"
}
