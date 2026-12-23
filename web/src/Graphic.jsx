import { useEffect, useState } from 'preact/hooks'
import badgeUrl from './assets/wpr-typewriter-badge.png'
import wordmarkUrl from './assets/wpr-wordmark.png'
import { GRAPHIC } from './copy.js'
import { explainRule } from './glossary.js'
import RuleIcon from './RuleIcon.jsx'
import { apMonthYear, isSmallMonth, monthName, shareLabel } from './wording.js'

const TREND_MONTHS = 12

/**
 * Fixed-size pictures for the monthly story, drawn from the monthly summary:
 *   ?graphic=social&month=YYYY-MM   1200 x 630, for social posts and link previews
 *   ?graphic=chart&month=YYYY-MM    1200 x 675, for the body of the story
 * build/story_graphics.py photographs them into PNG files.
 *
 * Countywide figures only. No restaurant is named or counted here.
 */
export default function Graphic({ kind, month, getJson }) {
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    Promise.all([getJson('month/index.json'), getJson('meta.json')])
      .then(async ([index, meta]) => {
        const chosen = month || index.months[index.months.length - 1]
        setData({ summary: await getJson(`month/${chosen}.json`), trend: index.trend || [], demo: Boolean(meta.demo), smallMonth: meta.small_month || 0 })
      })
      .catch(() => setFailed(true))
  }, [])

  if (failed) return <p className="notice" role="alert">No monthly summary for {month || 'the latest month'}.</p>
  if (!data) return null
  const { summary, trend, demo, smallMonth } = data
  const percent = summary.inspections ? Math.round(summary.no_priority_share * 100) : 0

  return (
    <div className={`graphic graphic-${kind}`} data-ready="true">
      <div className="graphic-flag">
        <img src={badgeUrl} alt="" width="56" height="56" />
        <img className="graphic-wordmark" src={wordmarkUrl} alt="Wausau Pilot &amp; Review" />
        <span>{GRAPHIC.kicker} · {monthName(summary.month)}</span>
      </div>

      {kind === 'chart'
        ? <ChartBody summary={summary} trend={trend} smallMonth={smallMonth} />
        : <SocialBody summary={summary} percent={percent} small={isSmallMonth(summary.inspections, smallMonth)} />}

      <div className="graphic-foot">
        <span>{GRAPHIC.source}</span>
        <span>wausaupilotandreview.com</span>
      </div>
      {demo && <div className="graphic-demo">{GRAPHIC.demo}</div>}
    </div>
  )
}

function SocialBody({ summary, percent, small }) {
  const cited = summary.priority_codes.slice(0, 3)
  return (
    <div className="graphic-social-body">
      <div className="graphic-figure">
        <div className={`graphic-number${small ? ' is-count' : ''}`}>
          {small ? `${summary.no_priority_count} of ${summary.inspections}` : `${percent}%`}
        </div>
        <div className="graphic-claim">{small ? GRAPHIC.claimCount : GRAPHIC.claim}</div>
        {!small && (
          <div className="graphic-of">
            {summary.no_priority_count} of {summary.inspections} {summary.inspections === 1 ? 'inspection' : 'inspections'}
          </div>
        )}
      </div>
      <div className="graphic-cited">
        <div className="graphic-label">{cited.length ? GRAPHIC.cited : GRAPHIC.noneCited}</div>
        {cited.map((c) => {
          const rule = explainRule(c.code)
          return (
            <div className="graphic-rule" key={c.code}>
              <RuleIcon code={c.code} />
              <span className="graphic-rule-name">{rule ? rule.name : c.title}</span>
              <span className="graphic-rule-count">{c.count} {c.count === 1 ? 'time' : 'times'}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function ChartBody({ summary, trend, smallMonth }) {
  const upTo = trend.findIndex((t) => t.month === summary.month)
  const shown = trend.slice(Math.max(0, upTo - TREND_MONTHS + 1), upTo + 1).filter((t) => t.inspections > 0)
  return (
    <div className="graphic-chart-body">
      <h1>{GRAPHIC.chartTitle}</h1>
      <div className="graphic-plot">
        {shown.map((t) => {
          const p = Math.round(t.no_priority_share * 100)
          return (
            <div className={`graphic-col${t.month === summary.month ? ' is-current' : ''}${isSmallMonth(t.inspections, smallMonth) ? ' is-small' : ''}`} key={t.month}>
              <span className="graphic-col-value">{shareLabel(t.no_priority_share, t.inspections, smallMonth)}</span>
              <span className="graphic-col-bar"><span style={{ height: `${p}%` }} /></span>
              <span className="graphic-col-month">{apMonthYear(`${t.month}-01`)}</span>
              <span className="graphic-col-n">{t.inspections} {t.inspections === 1 ? 'visit' : 'visits'}</span>
            </div>
          )
        })}
      </div>
      <p>{GRAPHIC.chartNote}</p>
    </div>
  )
}
