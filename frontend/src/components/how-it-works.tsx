import InkOrbitFeatures from "@/components/ui/ink-orbit-features"
import type { Backtest } from "@/lib/api"
import { t } from "@/lib/text"

const DIAMOND = "M12 2.5 21.5 12 12 21.5 2.5 12zM12 7.5 7.5 12 12 16.5 16.5 12z"

/** Monthly closing balances from the backtest equity curve (real data, not a forecast). */
function monthly(bt: Backtest | null): number[] {
  if (!bt || bt.equity.length < 2) return []
  const byMonth = new Map<string, number>()
  for (const p of bt.equity) {
    const d = new Date(p.time * 1000)
    byMonth.set(d.getUTCFullYear() + "-" + d.getUTCMonth(), p.value)
  }
  return [bt.equity[0].value, ...byMonth.values()]
}

/** "How it works" section built on the ink-orbit features bento. */
export function HowItWorks({ bt, botLabel }: { bt: Backtest | null; botLabel: string }) {
  const values = monthly(bt)
  return (
    <div id="nasil">
      <InkOrbitFeatures
        theme="auto"
        brand="Kripto Sinyal"
        markPath={DIAMOND}
        team={t.how.team}
        tag={t.how.tag}
        title={t.how.title}
        collaboration={t.how.open}
        reports={t.how.record}
        integrations={{
          title: t.how.services.title,
          description: t.how.services.description,
          tools: ["Binance", "Telegram", "SQLite", t.how.services.panel],
          syncingLabel: t.how.services.syncing,
          idleLabel: t.how.services.idle,
        }}
        insights={{
          title: t.how.tested.title,
          description: t.how.tested.description(botLabel),
          values: values.length > 2 ? values : [10, 10, 10],
          forecastFrom: null,
          pointLabel: t.how.tested.month,
        }}
      />
    </div>
  )
}
