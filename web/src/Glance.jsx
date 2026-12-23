import { useEffect, useRef, useState } from 'preact/hooks'
import { GLANCE_TOP_RULES, GLANCE_TREND_MONTHS } from './config.js'
import { explainRule } from './glossary.js'
import RuleIcon from './RuleIcon.jsx'
import { COVERAGE } from './copy.js'
import { apMonthYear, countWord, isSmallMonth, monthName, shareLabel, typeBreakdown } from './wording.js'

/**
 * The same countywide share, month by month, for the months up to the one
 * shown. One column per month; choosing a column shows that month.
 */
function Trend({ trend, month, onPick, refocus, smallMonth }) {
  const plot = useRef(null)
  // After an arrow key chose a month the panel is redrawn: put focus back on the chosen column.
  useEffect(() => {
    if (!refocus.current || !plot.current) return
    refocus.current = false
    const chosen = plot.current.querySelector('[aria-pressed="true"]')
    if (chosen) chosen.focus({ preventScroll: true })
  }, [])
  const upTo = trend.findIndex((t) => t.month === month)
  const shown = trend.slice(Math.max(0, upTo - GLANCE_TREND_MONTHS + 1), upTo + 1)
    .filter((t) => t.inspections > 0)
  if (shown.length < 3) return null
  const current = shown.find((t) => t.month === month)

  /** One tab stop for the whole chart; arrow keys, Home and End move between months. */
  function onKey(event) {
    const at = shown.indexOf(current)
    const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: shown.length - 1 }[event.key]
    if (to === undefined) return
    event.preventDefault()
    if (to < 0 || to >= shown.length || to === at) return
    refocus.current = true
    onPick(shown[to].month)
  }
  // "72% of 25" in an ordinary month, "2 of 5" in a small one.
  const said = (t) => (isSmallMonth(t.inspections, smallMonth)
    ? shareLabel(t.no_priority_share, t.inspections, smallMonth)
    : `${Math.round(t.no_priority_share * 100)}% of ${t.inspections}`)
  return (
    <div className="trend">
      <h3>Month by month</h3>
      {current && (
        <div className="trend-now" aria-hidden="true">
          {monthName(current.month)}: {said(current)} {current.inspections === 1 ? 'inspection' : 'inspections'}
        </div>
      )}
      <div className="trend-plot" ref={plot} role="group" onKeyDown={onKey}
        aria-label="Share of inspections with no priority violation, by month. Arrow keys move between months.">
        {shown.map((t) => {
          const percent = Math.round(t.no_priority_share * 100)
          return (
            <button type="button" key={t.month} aria-pressed={t.month === month} tabIndex={t.month === month ? 0 : -1}
              className={isSmallMonth(t.inspections, smallMonth) ? 'is-small' : undefined}
              onClick={() => onPick(t.month)} title={`${monthName(t.month)}: ${said(t)}`}>
              <span className="sr-only">{monthName(t.month)}: {said(t)} {t.inspections === 1 ? 'inspection' : 'inspections'}</span>
              <span className="trend-bar" aria-hidden="true"><span style={{ height: `${percent}%` }} /></span>
            </button>
          )
        })}
      </div>
      <div className="trend-axis" aria-hidden="true">
        <span>{apMonthYear(`${shown[0].month}-01`)}</span>
        <span>{apMonthYear(`${shown[shown.length - 1].month}-01`)}</span>
      </div>
      <p className="muted">Each column is the share of that month's inspections with no priority violation. A full-height column is 100%. Months with few inspections swing more, and months with none are left out.{shown.some((t) => isSmallMonth(t.inspections, smallMonth)) && <> {COVERAGE.smallColumns}</>}</p>
    </div>
  )
}

/**
 * The county's month in context, from the monthly summary. It shows totals
 * and which rules were cited most. It never names or counts a restaurant.
 */
export default function Glance({ getJson, smallMonth = 0 }) {
  const [months, setMonths] = useState(null)
  const [trend, setTrend] = useState([])
  const [month, setMonth] = useState(null)
  const [summary, setSummary] = useState(null)
  const refocus = useRef(false)

  useEffect(() => {
    getJson('month/index.json')
      .then((d) => { setMonths(d.months); setTrend(d.trend || []); setMonth(d.months[d.months.length - 1]) })
      .catch(() => setMonths([]))   // no summaries built: show nothing
  }, [])

  useEffect(() => {
    if (!month) return undefined
    let current = true
    getJson(`month/${month}.json`).then((d) => { if (current) setSummary(d) }).catch(() => {})
    return () => { current = false }
  }, [month])

  if (!months || months.length === 0 || !summary) return null

  const at = months.indexOf(summary.month)
  const total = summary.inspections
  const clear = summary.no_priority_count
  const percent = total ? Math.round(summary.no_priority_share * 100) : 0
  const small = isSmallMonth(total, smallMonth)
  const cited = summary.priority_codes.slice(0, GLANCE_TOP_RULES)
  const most = cited.length ? cited[0].count : 1

  return (
    <section className="glance" aria-labelledby="glance-title">
      <div className="glance-top">
        <h2 id="glance-title">Marathon County, {monthName(summary.month)}</h2>
        <div className="glance-nav">
          <button type="button" disabled={at <= 0} onClick={() => setMonth(months[at - 1])}
            aria-label="Earlier month">&larr;</button>
          <button type="button" disabled={at >= months.length - 1} onClick={() => setMonth(months[at + 1])}
            aria-label="Later month">&rarr;</button>
        </div>
      </div>

      {total === 0 ? <p className="muted">No inspections on record for this month.</p> : (
        <div key={summary.month} className="glance-body">
          <div className="glance-figure">
            <span className="glance-number">{small ? `${clear} of ${total}` : `${percent}%`}</span>
            <span className="glance-claim">
              {small ? (total === 1 ? 'inspection' : 'inspections') : 'of inspections'} recorded <strong>no priority violation</strong>
              {!small && <span className="glance-of"> {clear} of {total}</span>}
            </span>
          </div>
          {small ? <p className="muted glance-small">{COVERAGE.smallMonth}</p> : (
            <div className="meter" role="img" aria-label={`${clear} of ${total} ${total === 1 ? 'inspection' : 'inspections'} recorded no priority violation`}>
              <span style={{ width: `${percent}%` }} />
            </div>
          )}
          <p className="muted">That month had {countWord(total)} {total === 1 ? 'inspection' : 'inspections'}: {typeBreakdown(summary.inspections_by_type)}.</p>

          <Trend trend={trend} month={summary.month} onPick={setMonth} refocus={refocus} smallMonth={smallMonth} />

          <h3>Rules inspectors cited most often</h3>
          {cited.length === 0 ? <p className="muted">No priority violations were recorded this month.</p> : (
            <>
              <ol className="cited">
                {cited.map((c) => {
                  const rule = explainRule(c.code)
                  return (
                    <li key={c.code}>
                      <RuleIcon code={c.code} />
                      <div className="cited-text">
                      <div className="cited-head">
                        <span className="cited-name">{rule ? rule.name : c.title}</span>
                        <span className="cited-count">{c.count} {c.count === 1 ? 'time' : 'times'}</span>
                      </div>
                      <div className="cited-bar"><span style={{ width: `${(c.count / most) * 100}%` }} /></div>
                      <div className="cited-code">Food code {c.code}{rule ? ` · ${c.title}` : ''}</div>
                      </div>
                    </li>
                  )
                })}
              </ol>
              <p className="muted">Priority items across every inspection that month. These counts are countywide; no restaurant is attached to them.</p>
            </>
          )}
        </div>
      )}
    </section>
  )
}
