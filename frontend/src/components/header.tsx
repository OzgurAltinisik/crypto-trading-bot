import { Activity, BellRing, CircleOff } from "lucide-react"

import { DAILY, type Overview } from "@/lib/api"
import { ago } from "@/lib/format"
import { lang, locale, switchLang } from "@/lib/lang"
import { t } from "@/lib/text"
import { cn } from "@/lib/utils"

export function Logo({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
      <path d="M12 2.5 21.5 12 12 21.5 2.5 12z" fill="none" stroke="currentColor" strokeWidth="1.8" />
      <path d="M12 7.5 16.5 12 12 16.5 7.5 12z" fill="currentColor" />
    </svg>
  )
}

export function LangSwitch() {
  return (
    <span className="inline-flex border border-line bg-paper p-0.5" role="group" aria-label={t.close}>
      {(["en", "tr"] as const).map((l) => (
        <button
          key={l}
          type="button"
          lang={l}
          aria-pressed={l === lang}
          aria-label={l === "en" ? "English" : "Türkçe"}
          onClick={() => l !== lang && switchLang(l)}
          className={cn("px-1.5 py-0.5 font-mono text-[11px] uppercase transition-colors", l === lang ? "bg-inv text-inv-ink" : "text-muted hover:text-ink")}
        >
          {l}
        </button>
      ))}
    </span>
  )
}

export function Header({ overview, error, updatedAt }: { overview: Overview | null; error: Error | null; updatedAt: Date | null }) {
  const online = overview?.engine.online
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-paper/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1180px] items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <a href="#" className="flex items-center gap-2.5 text-ink no-underline">
          <span className="grid size-8 shrink-0 place-items-center bg-inv text-inv-ink">
            <Logo className="size-4.5" />
          </span>
          <span className="leading-tight">
            <span className="block text-[15px] font-semibold tracking-tight sm:whitespace-nowrap">Kripto Sinyal</span>
            <span className="hidden font-mono text-[10.5px] whitespace-nowrap tracking-[0.06em] text-faint sm:block lg:hidden xl:block">paper trading · binance</span>
          </span>
        </a>
        <nav className="hidden items-center gap-4 text-[13px] whitespace-nowrap text-muted lg:flex xl:gap-6">
          <a className="hover:text-ink" href="#botlar">{t.nav.bots}</a>
          <a className="hover:text-ink" href="#grafik">{t.nav.chart}</a>
          <a className="hover:text-ink" href="#backtest">{t.nav.backtest}</a>
          <a className="hover:text-ink" href="#islemler">{t.nav.trades}</a>
          <a className="hover:text-ink" href="#nasil">{t.nav.how}</a>
          <a className="hover:text-ink" href="/alistirma">{t.nav.practice}</a>
          {DAILY && <a className="hover:text-ink" href="/tahmin">{t.nav.daily}</a>}
        </nav>
        <div className="flex items-center gap-2 sm:gap-3">
          <LangSwitch />
          <a
            href="#bildirim"
            className="inline-flex items-center gap-1.5 bg-inv px-2.5 py-1.5 text-[12.5px] font-semibold whitespace-nowrap text-inv-ink hover:opacity-90"
          >
            <BellRing className="size-3.5" />
            <span className="hidden sm:inline">{t.nav.alerts}</span>
          </a>
          <span
            className={cn(
              "inline-flex items-center gap-2 border px-2.5 py-1 text-[12.5px] font-medium sm:whitespace-nowrap",
              error ? "border-down/40 text-down" : online ? "border-line text-soft" : "border-down/40 text-down",
            )}
            title={
              overview?.engine.heartbeat
                ? (overview.engine.copy ? t.status.fromBots : t.status.check) + new Date(overview.engine.heartbeat).toLocaleString(locale)
                : undefined
            }
          >
            {error ? (
              <>
                <CircleOff className="size-3.5" /> {t.status.offline}
              </>
            ) : !overview ? (
              <>{t.status.connecting}</>
            ) : online ? (
              <>
                <span className="relative grid size-2 place-items-center">
                  <span className="pulse-dot absolute size-2 rounded-full bg-up/50" />
                  <span className="size-1.5 rounded-full bg-up" />
                </span>
                {overview.engine.copy ? t.status.botsRun : t.status.engineRuns}
              </>
            ) : (
              <>
                <Activity className="size-3.5" />
                {overview.engine.copy
                  ? t.status.last(ago(overview.engine.heartbeat))
                  : overview.engine.heartbeat
                    ? t.status.stopped(ago(overview.engine.heartbeat))
                    : t.status.off}
              </>
            )}
          </span>
          {updatedAt && (
            <span className="hidden font-mono text-[11px] text-faint sm:inline lg:hidden xl:inline">
              {updatedAt.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
            </span>
          )}
        </div>
      </div>
    </header>
  )
}
