import { useEffect, useMemo, useRef, useState } from 'react'
import {
  CONTACT_EMAIL, CONTACT_POST, MAX_RESULTS, SHOW_STATUS_IN_RESULTS, SOURCE_URL,
} from './config.js'
import {
  apDate, categoryLabel, historySummary, statusSentence, streakLabel, typeLabel, violationTags,
} from './wording.js'

const DATA = `${import.meta.env.BASE_URL}data/`

async function getJson(path) {
  const response = await fetch(DATA + path)
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`)
  return response.json()
}

/** Tell a parent page how tall the embed is, so its iframe can fit. */
function usePostHeight() {
  useEffect(() => {
    if (window.parent === window) return undefined
    const post = () => window.parent.postMessage(
      { type: 'wpr-inspections:height', height: document.documentElement.scrollHeight }, '*')
    const observer = new ResizeObserver(post)
    observer.observe(document.body)
    post()
    return () => observer.disconnect()
  }, [])
}

export default function App() {
  const [index, setIndex] = useState(null)
  const [meta, setMeta] = useState(null)
  const [failed, setFailed] = useState(false)
  const [query, setQuery] = useState('')
  const [pickedId, setPickedId] = useState(() => decodeURIComponent(window.location.hash.slice(1)))
  const [detail, setDetail] = useState(null)
  const detailRef = useRef(null)
  usePostHeight()

  useEffect(() => {
    Promise.all([getJson('index.json'), getJson('meta.json')])
      .then(([i, m]) => { setIndex(i.facilities); setMeta(m) })
      .catch(() => setFailed(true))
  }, [])

  const picked = index && index.find((f) => f.id === pickedId)

  useEffect(() => {
    setDetail(null)
    if (!picked) return undefined
    let current = true
    getJson(`facility/${picked.id}.json`)
      .then((d) => { if (current) setDetail(d) })
      .catch(() => { if (current) setFailed(true) })
    return () => { current = false }
  }, [picked && picked.id])

  const matches = useMemo(() => {
    if (!index) return []
    const q = query.trim().toLowerCase()
    return q ? index.filter((f) => f.name.toLowerCase().includes(q)) : index
  }, [index, query])

  function pick(id) {
    setPickedId(id)
    window.history.replaceState(null, '', id ? `#${encodeURIComponent(id)}` : window.location.pathname)
    if (id) requestAnimationFrame(() => detailRef.current && detailRef.current.focus())
  }

  if (failed) {
    return <div className="page"><p className="notice" role="alert">The inspection records could not be loaded. Please try again later.</p></div>
  }

  const shown = matches.slice(0, MAX_RESULTS)
  return (
    <div className={`page${picked ? ' has-selection' : ''}`}>
      <div className="wrap">
        {meta && meta.demo && (
          <div className="demo-banner">Demonstration data. Every restaurant, address and inspection result on this page is invented.</div>
        )}

        <header className="masthead">
          <div className="kicker">Wausau Pilot &amp; Review</div>
          <h1>Restaurant inspections</h1>
          <p>Look up a Marathon County restaurant to see what health inspectors found on their most recent visit, in the county's own terms.</p>
        </header>

        <div className="columns">
          <div className="search-col">
            <label htmlFor="q">Search by restaurant name</label>
            <input id="q" type="search" value={query} placeholder="Start typing a name"
              autoComplete="off" onChange={(e) => setQuery(e.target.value)} />
            <div className="count" aria-live="polite">
              {index ? `${matches.length} of ${index.length} restaurants, A to Z` : 'Loading…'}
            </div>
            <div className="results">
              {shown.map((f) => (
                <button type="button" key={f.id} className="result"
                  aria-pressed={f.id === pickedId} onClick={() => pick(f.id)}>
                  <span className="result-name">{f.name}</span>
                  <span className="result-addr">{f.address}</span>
                  {SHOW_STATUS_IN_RESULTS && (
                    <span className="result-status">
                      {statusSentence(f.status)}
                      {f.status && <span className="result-date"> Inspected {apDate(f.status.date)}.</span>}
                    </span>
                  )}
                </button>
              ))}
              {index && matches.length === 0 && (
                <p className="notice">No restaurant matches that name. Check the spelling, or try one word of the name.</p>
              )}
              {matches.length > shown.length && (
                <p className="notice">Showing the first {shown.length}, A to Z. Type more of the name to narrow the list.</p>
              )}
            </div>
          </div>

          <article className="detail" ref={detailRef} tabIndex={-1} aria-live="polite">
            {picked && (
              <button type="button" className="back" onClick={() => pick('')}>Back to search</button>
            )}
            {!picked && <EmptyDetail />}
            {picked && !detail && <p className="muted">Loading…</p>}
            {picked && detail && <Detail facility={detail} threshold={meta.streak_threshold} />}
            <Categories />
          </article>
        </div>

        <footer>
          Source: <a href={SOURCE_URL} target="_blank" rel="noreferrer">Marathon County Health Department inspection reports</a>.
          {' '}Categories and the &ldquo;repeat&rdquo; and &ldquo;corrected&rdquo; labels are the inspector's. Wausau Pilot &amp; Review does not score or rank restaurants.
          {meta && <> Last updated {apDate(meta.updated)}.</>}
          {' '}Owners with a question about their record can write to <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> or {CONTACT_POST}.
        </footer>
      </div>
    </div>
  )
}

function EmptyDetail() {
  return (
    <div className="empty">
      <h2>Choose a restaurant</h2>
      <p>Search by name, then select a restaurant to see its most recent inspection and its history.</p>
    </div>
  )
}

function Detail({ facility, threshold }) {
  const [coreOpen, setCoreOpen] = useState(false)
  const status = facility.status
  const routine = status
    && facility.inspections.find((i) => i.type === 'Routine' && i.date === status.date)
  const followUp = status && status.follow_up
    && facility.inspections.find((i) => i.type === 'Follow Up' && i.date === status.follow_up.date)
  const items = routine ? routine.violations.filter((v) => v.category !== 'Core') : []
  const core = routine ? routine.violations.filter((v) => v.category === 'Core') : []
  const complexity = (routine || facility.inspections[0] || {}).complexity

  return (
    <>
      <div className="head">
        <h2>{facility.name}</h2>
        <div className="addr">{facility.address}</div>
        <div className="meta">{facility.type}{complexity ? ` · Complexity: ${complexity}` : ''}</div>
      </div>

      <div className="status">
        <div className="status-label">
          {status ? `Most recent routine inspection · ${apDate(status.date)}` : 'Most recent routine inspection'}
        </div>
        <p className="status-sentence">{statusSentence(status)}</p>
        {status && status.clean_streak >= threshold && (
          <div className="streak">{streakLabel(status.clean_streak)}</div>
        )}
        <p className="muted">An inspection records one visit on one day. Conditions can be better or worse on any other day.</p>
      </div>

      {items.length > 0 && (
        <section className="items">
          <h3>What the inspector recorded</h3>
          {items.map((v) => (
            <div className="item" key={`${v.item}-${v.code}`}>
              <div className="item-meta">{categoryLabel(v.category)} · Food code {v.code}</div>
              <div className="item-title">{v.title}</div>
              <p>{v.observation}</p>
              {v.correction && <p className="correction"><strong>Correction:</strong> {v.correction}</p>}
              <Tags tags={violationTags(v, routine, followUp)} />
            </div>
          ))}
        </section>
      )}

      {core.length > 0 && (
        <section className="core">
          <button type="button" aria-expanded={coreOpen} onClick={() => setCoreOpen(!coreOpen)}>
            {coreOpen ? 'Hide' : 'Show'} facilities and maintenance ({core.length} {core.length === 1 ? 'item' : 'items'})
          </button>
          <p className="muted">Upkeep, cleaning and building items. The food code does not treat these as direct food safety hazards.</p>
          {coreOpen && (
            <ul>
              {core.map((v) => (
                <li key={`${v.item}-${v.code}`}>
                  {v.observation}
                  <Tags tags={violationTags(v, routine, followUp)} />
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      <section className="history">
        <h3>Inspection history</h3>
        {facility.inspections.length === 0 && <p className="muted">The county lists no inspections for this license.</p>}
        {facility.inspections.map((i) => (
          <div className="history-row" key={`${i.date}-${i.type}`}>
            <span className="history-when">{apDate(i.date)} · {typeLabel(i.type)}</span>
            <span className="history-what">
              {historySummary(i)}
              {i.report_url && <> · <a href={i.report_url} target="_blank" rel="noreferrer">County report</a></>}
            </span>
          </div>
        ))}
        <p className="muted">History covers this license only. A restaurant that changed owners or licenses starts a new record.</p>
      </section>
    </>
  )
}

function Tags({ tags }) {
  if (tags.length === 0) return null
  return <div className="tags">{tags.map((t) => <span className="tag" key={t}>{t}</span>)}</div>
}

function Categories() {
  return (
    <section className="categories">
      <h3>The county's three categories</h3>
      <div><strong>Priority.</strong> A practice that directly prevents foodborne illness, such as cooking and holding temperatures or handwashing.</div>
      <div><strong>Priority foundation.</strong> Something that supports a priority practice, such as soap at the handwashing sink, a sanitizer test kit or trained staff.</div>
      <div><strong>Core.</strong> General sanitation, upkeep and the condition of the building and equipment.</div>
    </section>
  )
}
