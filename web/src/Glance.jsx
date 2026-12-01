import { useEffect, useState } from 'react'
import { GLANCE_TOP_RULES } from './config.js'
import { explainRule } from './glossary.js'
import { monthName, typeBreakdown } from './wording.js'

/**
 * The county's month in context, from the monthly summary. It shows totals
 * and which rules were cited most. It never names or counts a restaurant.
 */
export default function Glance({ getJson }) {
  const [months, setMonths] = useState(null)
  const [month, setMonth] = useState(null)
  const [summary, setSummary] = useState(null)

  useEffect(() => {
    getJson('month/index.json')
      .then((d) => { setMonths(d.months); setMonth(d.months[d.months.length - 1]) })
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
  const cited = summary.priority_codes.slice(0, GLANCE_TOP_RULES)
  const most = cited.length ? cited[0].count : 1

  return (
    <section className="glance" aria-labelledby="glance-title">
      <div className="glance-top">
        <div>
          <div className="glance-kicker">Marathon County at a glance</div>
          <h2 id="glance-title">{monthName(summary.month)}</h2>
        </div>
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
            <span className="glance-number">{percent}%</span>
            <span className="glance-claim">
              of inspections recorded <strong>no priority violation</strong>
              <span className="glance-of"> {clear} of {total}</span>
            </span>
          </div>
          <div className="meter" role="img" aria-label={`${clear} of ${total} inspections recorded no priority violation`}>
            <span style={{ width: `${percent}%` }} />
          </div>
          <p className="muted">{total} {total === 1 ? 'inspection' : 'inspections'} that month: {typeBreakdown(summary.inspections_by_type)}.</p>

          <h3>Rules inspectors cited most often</h3>
          {cited.length === 0 ? <p className="muted">No priority violations were recorded this month.</p> : (
            <>
              <ol className="cited">
                {cited.map((c) => {
                  const rule = explainRule(c.code)
                  return (
                    <li key={c.code}>
                      <div className="cited-head">
                        <span className="cited-name">{rule ? rule.name : c.title}</span>
                        <span className="cited-count">{c.count} {c.count === 1 ? 'time' : 'times'}</span>
                      </div>
                      <div className="cited-bar"><span style={{ width: `${(c.count / most) * 100}%` }} /></div>
                      <div className="cited-code">Food code {c.code}{rule ? ` · ${c.title}` : ''}</div>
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
