import { ArrowLeft, BellOff, Check, CircleAlert } from "lucide-react"
import React from "react"

import { Frame } from "@/components/frame"
import { LangSwitch, Logo } from "@/components/header"
import { BotPicker, EventsPicker } from "@/components/subscribe"
import { api, DAILY, type Events, type SiteConfig, type Subscription } from "@/lib/api"
import { t } from "@/lib/text"

export function Shell({ children, wide = false }: { children: React.ReactNode; wide?: boolean | "full" }) {
  const width = wide === "full" ? "max-w-[1180px]" : wide ? "max-w-[980px]" : "max-w-[760px]"
  return (
    <>
      <header className="border-b border-line bg-paper/85 backdrop-blur-md">
        <div className={`mx-auto flex ${width} items-center justify-between px-4 py-3 sm:px-6`}>
          <a href="/" className="flex items-center gap-2.5 text-ink">
            <span className="grid size-8 place-items-center bg-inv text-inv-ink">
              <Logo className="size-4.5" />
            </span>
            <span className="text-[15px] font-semibold tracking-tight">Kripto Sinyal</span>
          </a>
          <span className="flex items-center gap-4">
            <LangSwitch />
            <a href="/" aria-label={t.nav.back} className="inline-flex items-center gap-1.5 text-[13px] text-muted hover:text-ink">
              <ArrowLeft className="size-4 sm:size-3.5" /> <span className="hidden sm:inline">{t.nav.back}</span>
            </a>
          </span>
        </div>
      </header>
      <main className={`mx-auto ${width} px-4 py-10 sm:px-6`}>{children}</main>
    </>
  )
}

function Notice({ tone, children }: { tone: "up" | "down" | "neutral"; children: React.ReactNode }) {
  const Icon = tone === "up" ? Check : CircleAlert
  return (
    <div className={"mb-6 flex items-start gap-3 border p-4 text-[14px] " + (tone === "up" ? "border-line bg-up-bg" : tone === "down" ? "border-line bg-down-bg" : "border-line bg-paper")}>
      <Icon className={"mt-0.5 size-4 shrink-0 " + (tone === "up" ? "text-up" : tone === "down" ? "text-down" : "text-muted")} />
      <div>{children}</div>
    </div>
  )
}

/** /abonelik?token=…  — confirm result, change preferences, unsubscribe. */
export function ManagePage() {
  const q = new URLSearchParams(location.search)
  const token = q.get("token") ?? ""
  const status = q.get("durum")
  const [askLeave, setAskLeave] = React.useState(q.get("cik") === "1")
  const [sub, setSub] = React.useState<Subscription | null>(null)
  const [config, setConfig] = React.useState<SiteConfig | null>(null)
  const [bots, setBots] = React.useState<string[]>([])
  const [events, setEvents] = React.useState<Events>("all")
  const [phase, setPhase] = React.useState<"loading" | "ready" | "missing" | "saved" | "left">(token ? "loading" : "missing")
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    api<SiteConfig>("/api/config").then(setConfig).catch(() => {})
    if (!token) return
    api<Subscription>(`/api/subscriptions/${encodeURIComponent(token)}`)
      .then((s) => {
        setSub(s)
        setBots(s.bots)
        setEvents(s.events)
        setPhase("ready")
      })
      .catch(() => setPhase("missing"))
  }, [token])

  const save = async () => {
    setError(null)
    try {
      const s = await api<Subscription>(`/api/subscriptions/${encodeURIComponent(token)}`, { method: "PUT", body: { bots, events } })
      setSub(s)
      setPhase("saved")
    } catch (e) {
      setError((e as Error).message)
    }
  }
  const leave = async () => {
    setError(null)
    try {
      await api(`/api/subscriptions/${encodeURIComponent(token)}`, { method: "DELETE" })
      setPhase("left")
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <Shell>
      <div className="mb-1 font-mono text-[11px] tracking-[0.06em] text-faint">{t.manage.eyebrow}</div>
      <h1 className="mb-6 text-[28px] font-medium tracking-[-0.02em]">{t.manage.title}</h1>

      {status === "onaylandi" && phase !== "left" && (
        <Notice tone="up">
          <b>{t.manage.confirmed}</b> {t.manage.confirmedText}
        </Notice>
      )}

      {phase === "loading" && <p className="text-muted">{t.loading}</p>}

      {phase === "missing" && (
        <Notice tone="down">
          <b>{t.manage.missing}</b>
          <p className="mt-1 text-muted">
            {t.manage.missingText((s) => (
              <a href="/#bildirim" className="text-ink underline underline-offset-2">
                {s}
              </a>
            ))}
          </p>
        </Notice>
      )}

      {phase === "left" && (
        <Notice tone="neutral">
          <b>{t.manage.left}</b>
          <p className="mt-1 text-muted">{t.manage.leftText}</p>
        </Notice>
      )}

      {(phase === "ready" || phase === "saved") && sub && (
        <>
          {askLeave ? (
            <Frame innerClassName="p-5 sm:p-6">
              <BellOff className="mb-3 size-5" />
              <h2 className="text-lg font-semibold">{t.manage.ask}</h2>
              <p className="mt-1 text-[14px] text-muted">
                {t.manage.askText(<b className="text-ink">{sub.address}</b>)}
              </p>
              <div className="mt-5 flex flex-wrap gap-3">
                <button type="button" onClick={leave} className="bg-inv px-4 py-2.5 text-[14px] font-semibold text-inv-ink hover:opacity-90">
                  {t.manage.yes}
                </button>
                <button type="button" onClick={() => setAskLeave(false)} className="border border-line-strong px-4 py-2.5 text-[14px] hover:border-ink">
                  {t.manage.no}
                </button>
              </div>
            </Frame>
          ) : (
            <Frame innerClassName="grid gap-6 p-5 sm:p-6">
              <div className="flex flex-wrap items-baseline justify-between gap-2 text-[14px]">
                <span>
                  <span className="text-muted">{sub.channel === "email" ? t.manage.mail : "Telegram"}:</span> <b>{sub.address}</b>
                </span>
                {!sub.confirmed && <span className="text-[12.5px] text-down">{t.manage.unconfirmed}</span>}
              </div>
              {config && <BotPicker bots={config.bots} value={bots} onChange={setBots} />}
              <EventsPicker value={events} onChange={setEvents} />
              {error && <p className="text-[13px] text-down">{error}</p>}
              {phase === "saved" && (
                <p className="inline-flex items-center gap-1.5 text-[13px] text-up">
                  <Check className="size-4" /> {t.manage.saved}
                </p>
              )}
              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-5">
                <button
                  type="button"
                  onClick={save}
                  disabled={!bots.length}
                  className="bg-inv px-4 py-2.5 text-[14px] font-semibold text-inv-ink hover:opacity-90 disabled:opacity-50"
                >
                  {t.manage.save}
                </button>
                <button type="button" onClick={() => setAskLeave(true)} className="text-[13px] text-muted underline underline-offset-2 hover:text-down">
                  {t.manage.leave}
                </button>
              </div>
            </Frame>
          )}
        </>
      )}
    </Shell>
  )
}

/** /gizlilik — KVKK aydınlatma metni (information notice). */
export function PrivacyPage() {
  const [config, setConfig] = React.useState<SiteConfig | null>(null)
  React.useEffect(() => {
    api<SiteConfig>("/api/config").then(setConfig).catch(() => {})
  }, [])
  const contact = config?.contact_email
  const sections = t.privacy.sections({ email: config?.email_enabled ?? false, daily: DAILY })
  const rights = sections.length - 2 // the contact address belongs to the part about the visitor's rights
  return (
    <Shell>
      <div className="mb-1 font-mono text-[11px] tracking-[0.06em] text-faint">{t.privacy.eyebrow}</div>
      <h1 className="mb-2 text-[28px] font-medium tracking-[-0.02em]">{t.privacy.title}</h1>
      <p className="text-[13px] text-muted">{t.privacy.law}</p>
      <Frame className="mt-6" innerClassName="p-5 text-[14.5px] leading-relaxed text-soft sm:p-7">
        {sections.map((s, i) => (
          <React.Fragment key={s.h}>
            <h2 className="mt-8 mb-2 text-[17px] font-semibold tracking-tight">{s.h}</h2>
            <p>
              {s.p}
              {i === rights && contact && (
                <>
                  {" "}
                  {t.privacy.contact}{" "}
                  <a className="text-ink underline underline-offset-2" href={`mailto:${contact}`}>
                    {contact}
                  </a>
                </>
              )}
            </p>
          </React.Fragment>
        ))}
      </Frame>
    </Shell>
  )
}
