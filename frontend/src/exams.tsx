import { ArrowUpRight, Check, CircleHelp, Hourglass, X } from "lucide-react"
import { createChart, LineStyle, type Time } from "lightweight-charts"
import React from "react"

import { Frame, SectionTitle, Tag } from "@/components/frame"
import { chartTheme } from "@/components/price-chart"
import { usePoll, useScheme } from "@/hooks/use-data"
import type { Exam } from "@/lib/api"
import { cssVar, pct, tone, usd0, when } from "@/lib/format"
import { locale } from "@/lib/lang"
import { t } from "@/lib/text"
import { Shell } from "@/pages"

const VERDICT = {
  failed: { tone: "down", icon: X },
  held: { tone: "up", icon: Check },
  running: { tone: "neutral", icon: Hourglass },
  unclear: { tone: "neutral", icon: CircleHelp },
} as const

const day = (iso: string) => new Date(iso + "T12:00:00Z").toLocaleDateString(locale, { day: "numeric", month: "long", year: "numeric" })

/** Value of 1.000 $ over the years, with the day the video came out marked. */
function ExamChart({ exam, scheme }: { exam: Exam; scheme: string }) {
  const el = React.useRef<HTMLDivElement>(null)
  React.useEffect(() => {
    if (!el.current || !exam.series) return
    const c = createChart(el.current, { autoSize: true, ...chartTheme(), handleScroll: false, handleScale: false, rightPriceScale: { mode: 1, borderColor: cssVar("--line") } })
    const line = (color: string, width: 1 | 2, style: LineStyle) =>
      c.addLineSeries({ color, lineWidth: width, lineStyle: style, priceLineVisible: false, lastValueVisible: false, priceFormat: { type: "custom", formatter: (v: number) => usd0(v) } })
    const hold = line(cssVar("--faint"), 1, LineStyle.Dotted)
    const mine = line(cssVar("--ink"), 2, LineStyle.Solid)
    hold.setData(exam.series.map((p) => ({ time: p.time as Time, value: p.hold })))
    mine.setData(exam.series.map((p) => ({ time: p.time as Time, value: p.value })))
    const out = new Date(exam.published + "T00:00:00Z").getTime() / 1000
    const at = exam.series.filter((p) => p.time <= out).pop()
    if (at) mine.setMarkers([{ time: at.time as Time, position: "aboveBar", shape: "arrowDown", color: cssVar("--down"), text: t.exams.published }])
    const n = exam.series.length
    c.timeScale().setVisibleLogicalRange({ from: 0, to: n * 1.07 }) // room for the label of a recent video
    return () => c.remove()
  }, [exam, scheme])
  return <div ref={el} className="h-[240px] w-full" role="img" aria-label={t.exams.aria(exam.title, usd0(exam.until), usd0(exam.since))} />
}

function Money({ label, value, sub, className }: { label: string; value: string; sub?: string; className?: string }) {
  return (
    <div className="border border-line bg-paper p-3">
      <div className="font-mono text-[10.5px] tracking-[0.06em] text-faint">{label}</div>
      <div className={"tabular mt-1 text-[19px] font-semibold tracking-tight " + (className ?? "")}>{value}</div>
      {sub && <div className="tabular mt-0.5 text-[11.5px] text-muted">{sub}</div>}
    </div>
  )
}

function ExamCard({ exam: raw, scheme }: { exam: Exam; scheme: string }) {
  const exam = { ...raw, ...t.exams.texts[raw.id] }
  const v = VERDICT[exam.verdict]
  return (
    <Frame innerClassName="p-4 sm:p-5">
      <SectionTitle
        eyebrow={exam.market}
        title={exam.title}
        right={
          <Tag tone={v.tone}>
            <v.icon className="size-3.5" /> {t.exams.verdict[exam.verdict]}
          </Tag>
        }
      />
      <p className="text-[14px] leading-relaxed text-soft">{exam.claim}</p>
      <a href={exam.video} target="_blank" rel="noreferrer" className="mt-1 inline-flex items-center gap-1 text-[12.5px] text-muted underline underline-offset-2 hover:text-ink">
        {exam.channel}, {day(exam.published)} <ArrowUpRight className="size-3.5" />
      </a>
      {exam.result && <p className="mt-3 border border-line bg-paper p-3 text-[13.5px] leading-relaxed">{exam.result}</p>}
      {exam.series && (
        <>
          <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-3">
            <Money label={t.exams.until} value={usd0(exam.until)} sub={t.exams.untilSub} />
            <Money label={t.exams.since} value={usd0(exam.since)} sub={t.exams.fall(pct(exam.fall_since, 0))} className={tone((exam.since ?? 1000) - 1000)} />
            <Money label={t.exams.hold} value={usd0(exam.hold_since)} sub={t.exams.fall(pct(exam.hold_fall_since, 0))} />
          </div>
          <div className="mt-4 mb-1 flex flex-wrap gap-4 text-[12px] text-muted">
            <span className="inline-flex items-center gap-1.5">
              <i className="inline-block h-0.5 w-4 bg-ink" /> {t.exams.strategy}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <i className="inline-block w-4 border-t-2 border-dotted border-faint" /> {t.exams.holdLine}
            </span>
          </div>
          <ExamChart exam={exam} scheme={scheme} />
          <p className="mt-2 text-[12px] text-faint">{t.exams.note(when(exam.updated))}</p>
        </>
      )}
    </Frame>
  )
}

/** /sinav: what did a strategy do after its video was published? */
export function ExamsPage() {
  const scheme = useScheme()
  const { data, error } = usePoll<Exam[]>("/api/exams", 0)
  React.useEffect(() => {
    document.title = t.exams.title + " · Kripto Sinyal"
  }, [])
  return (
    <Shell wide>
      <h1 className="text-[28px] leading-tight font-medium tracking-[-0.02em] sm:text-[36px]">
        {t.exams.title} <span className="block text-faint">{t.exams.title2}</span>
      </h1>
      <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-muted">
        {t.exams.text}
      </p>
      <div className="mt-8 grid grid-cols-1 gap-6">
        {error ? (
          <p className="text-sm text-down">{t.exams.failed}{error.message}</p>
        ) : !data ? (
          <Frame innerClassName="grid h-[320px] place-items-center text-sm text-muted">{t.computing}</Frame>
        ) : (
          data.map((e) => <ExamCard key={e.id} exam={e} scheme={scheme} />)
        )}
      </div>
      <p className="mt-8 text-[12.5px] leading-relaxed text-muted">
        {t.exams.foot}
      </p>
    </Shell>
  )
}
