import { useEffect, useState } from 'preact/hooks'
import badgeUrl from './assets/wpr-typewriter-badge.png'
import { LOOKUP_PAGE_URL, SHOW_OWNER_REPLIES } from './config.js'
import { recordLink } from './shared.js'
import { CAUTION, REPLY } from './copy.js'
import { apDate, statusSentence, streakLabel } from './wording.js'

/**
 * One restaurant's current status as a compact card, for dropping into a
 * story about that restaurant: `?card=<Facility ID>`. Same sentence, same
 * date and same caution as the full lookup, with a link to the full record.
 */
export default function Card({ id, getJson }) {
  const [facility, setFacility] = useState(null)
  const [meta, setMeta] = useState(null)
  const [missing, setMissing] = useState(false)

  useEffect(() => {
    Promise.all([getJson(`facility/${encodeURIComponent(id)}.json`), getJson('meta.json')])
      .then(([f, m]) => { setFacility(f); setMeta(m) })
      .catch(() => setMissing(true))
  }, [id])

  const lookup = LOOKUP_PAGE_URL || `${window.location.origin}${window.location.pathname}`
  if (missing) {
    return (
      <div className="card">
        <p className="muted">This inspection record is not in the lookup. <a href={lookup} target="_blank" rel="noreferrer">Search all restaurants</a>.</p>
      </div>
    )
  }
  if (!facility) return <div className="card"><p className="muted">Loading…</p></div>

  const status = facility.status
  return (
    <article className="card">
      <div className="card-flag">
        <img src={badgeUrl} alt="" width="32" height="32" />
        <span>Wausau Pilot &amp; Review · Restaurant inspections</span>
      </div>
      {meta.demo && <div className="demo-banner">Demonstration data. This restaurant and its record are invented.</div>}
      <div className="head">
        <h2>{facility.name}</h2>
        <div className="addr">{facility.address}</div>
      </div>
      <div className="status">
        <div className="status-label">
          {status ? `Most recent routine inspection · ${apDate(status.date)}` : 'Most recent routine inspection'}
        </div>
        <p className="status-sentence">{statusSentence(status)}</p>
        {status && status.clean_streak >= meta.streak_threshold && (
          <div className="streak">{streakLabel(status.clean_streak)}</div>
        )}
        <p className="muted">{CAUTION}</p>
      </div>
      {SHOW_OWNER_REPLIES && facility.replies && facility.replies.length > 0 && <p className="card-reply">{REPLY.card}</p>}
      <p className="card-more">
        <a href={recordLink(facility.id, LOOKUP_PAGE_URL)} target="_blank" rel="noreferrer">See the full record and history</a>
        <span className="muted"> Source: Marathon County Health Department. Updated {apDate(meta.updated)}.</span>
      </p>
    </article>
  )
}
