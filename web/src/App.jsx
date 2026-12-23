import { useEffect, useMemo, useRef, useState } from 'preact/hooks'
import badgeUrl from './assets/wpr-typewriter-badge.png'
import wordmarkUrl from './assets/wpr-wordmark.png'
import {
  CONTACT_EMAIL, CONTACT_PHONE, CONTACT_POST, COUNTY_FOOD_URL, MAX_RESULTS, SHOW_GLANCE, SHOW_LETTER_BAR, SHOW_OWNER_REPLIES,
  SHOW_PLACE_FILTER,
  SHOW_RULE_EXPLAINERS, SHOW_STATUS_IN_RESULTS, SHOW_TIMELINE, SOURCE_URL, WPR_URL,
} from './config.js'
import {
  BROWSE, CAUTION, CORE_NOTE, COVERAGE, DEK, EMPTY, FOOTER, GUIDE, HISTORY_NOTE, HOW_IT_WORKS, NO_MATCH, NOTE_LABEL, OWNER_NOTE, PLACE_FILTER, STALE,
  PRINT_FOOT, REPLY, SEARCH_HINT, UNKNOWN_RECORD,
} from './copy.js'
import Glance from './Glance.jsx'
import Kitchen from './Kitchen.jsx'
import RuleIcon from './RuleIcon.jsx'
import Timeline from './Timeline.jsx'
import { explainRule } from './glossary.js'
import {
  filterFacilities, lettersIn, markMatches, placesIn, suggestFacilities, withSearchKeys,
} from './search.js'
import { getJson, recordLink, usePostHeight } from './shared.js'
import {
  ageOf, apDate, categoryLabel, historySummary, isStale, monthName, statusSentence, streakLabel, typeLabel, violationTags,
} from './wording.js'

const BASE_TITLE = document.title

// The last item ends with the editor's address, so the replies line goes before it.
const howItWorks = SHOW_OWNER_REPLIES
  ? [...HOW_IT_WORKS.slice(0, -1), REPLY.how, HOW_IT_WORKS[HOW_IT_WORKS.length - 1]]
  : HOW_IT_WORKS

/** While the archive is partial: how many restaurants, and how far back. Else null. */
function coverageOf(meta) {
  if (!meta || meta.complete !== false) return null
  return {
    count: meta.facility_count,
    since: meta.earliest_inspection ? monthName(meta.earliest_inspection.slice(0, 7)) : '',
  }
}

const idFromHash =() => decodeURIComponent(window.location.hash.slice(1))

export default function App() {
  const [index, setIndex] = useState(null)
  const [meta, setMeta] = useState(null)
  const [failed, setFailed] = useState(false)
  const [query, setQuery] = useState(() => new URLSearchParams(window.location.search).get('q') || '')
  const [pickedId, setPickedId] = useState(idFromHash)
  const [detail, setDetail] = useState(null)
  const [detailFailed, setDetailFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [letter, setLetter] = useState('')
  const [place, setPlace] = useState(() => new URLSearchParams(window.location.search).get('place') || '')
  const [limit, setLimit] = useState(MAX_RESULTS)
  // Town and letter buttons: open on a wide screen, folded away on a phone
  // unless a link arrived with a town already chosen.
  const [browseOpen, setBrowseOpen] = useState(
    () => Boolean(new URLSearchParams(window.location.search).get('place')) || !window.matchMedia('(max-width: 960px)').matches)
  const detailRef = useRef(null)
  const inputRef = useRef(null)
  const resultsRef = useRef(null)
  const rootRef = useRef(null)
  usePostHeight()

  useEffect(() => {
    Promise.all([getJson('index.json'), getJson('meta.json')])
      .then(([i, m]) => { setIndex(withSearchKeys(i.facilities)); setMeta(m) })
      .catch(() => setFailed(true))
  }, [])

  // Back/forward and hand-edited links move between records.
  useEffect(() => {
    const onHash = () => setPickedId(idFromHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // Embedded: the page around the lookup keeps its own address in step with
  // the open record, and tells the lookup when that address changes.
  useEffect(() => {
    if (window.parent === window) return undefined
    const onMessage = (event) => {
      if (event.source !== window.parent || !event.data || event.data.type !== 'wpr-inspections:open') return
      if (typeof event.data.id === 'string' && event.data.id !== idFromHash()) {
        window.location.hash = encodeURIComponent(event.data.id)
      }
    }
    window.addEventListener('message', onMessage)
    return () => window.removeEventListener('message', onMessage)
  }, [])
  useEffect(() => {
    if (window.parent !== window) window.parent.postMessage({ type: 'wpr-inspections:record', id: pickedId || '' }, '*')
  }, [pickedId])

  const picked = index && index.find((f) => f.id === pickedId)

  useEffect(() => {
    setDetail(null)
    setDetailFailed(false)
    if (!picked) return undefined
    let current = true
    getJson(`facility/${picked.id}.json`)
      .then((d) => { if (current) setDetail(d) })
      // One record failing to load leaves the list and search working.
      .catch(() => { if (current) setDetailFailed(true) })
    return () => { current = false }
  }, [picked && picked.id, attempt])

  const letters = useMemo(() => (index ? lettersIn(index) : []), [index])
  const matches = useMemo(
    () => (index ? filterFacilities(index, query, letter, place) : []), [index, query, letter, place])
  const places = useMemo(() => (index ? placesIn(index) : []), [index])
  useEffect(() => setLimit(MAX_RESULTS), [query, letter, place])
  // A shared link can name a community this data does not have.
  useEffect(() => { if (index && place && !places.includes(place)) setPlace('') }, [index])

  // Keep the search in the address, so a search can be shared or bookmarked.
  useEffect(() => {
    const url = new URL(window.location.href)
    if (query.trim()) url.searchParams.set('q', query.trim())
    else url.searchParams.delete('q')
    if (place) url.searchParams.set('place', place)
    else url.searchParams.delete('place')
    if (url.href !== window.location.href) window.history.replaceState(null, '', url)
  }, [query, place])

  useEffect(() => {
    document.title = picked ? `${picked.name} | ${BASE_TITLE}` : BASE_TITLE
  }, [picked && picked.id])

  function pick(id) {
    setPickedId(id)
    const url = id ? `#${encodeURIComponent(id)}` : window.location.pathname + window.location.search
    window.history.pushState(null, '', url)
    requestAnimationFrame(() => {
      const target = id ? detailRef.current : inputRef.current
      if (!target) return
      target.focus({ preventScroll: true })
      // One column (phone, narrow embed): the record replaces the list, so
      // bring its top into view. Inside an iframe the parent page has to do it.
      if (window.matchMedia('(max-width: 960px)').matches) {
        if (window.parent === window) {
          rootRef.current.scrollIntoView({ block: 'start' })
        } else {
          window.parent.postMessage({ type: 'wpr-inspections:top' }, '*')
        }
      }
    })
  }

  /** Arrow keys walk the result list; Up from the first row returns to the box. */
  function onListKey(event) {
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return
    const rows = [...resultsRef.current.querySelectorAll('.result')]
    const at = rows.indexOf(document.activeElement)
    const next = event.key === 'ArrowDown' ? at + 1 : at - 1
    if (next >= rows.length) return
    event.preventDefault()
    if (next < 0) inputRef.current.focus()
    else rows[next].focus()
  }

  function onInputKey(event) {
    if (event.key === 'ArrowDown') onListKey(event)
    else if (event.key === 'Escape' && query) { event.preventDefault(); setQuery('') }
    else if (event.key === 'Enter' && matches.length === 1) pick(matches[0].id)
  }

  if (failed) {
    return (
      <div className="page"><div className="wrap">
        <Flag />
        <p className="notice" role="alert">The inspection records could not be loaded. Please try again later.</p>
      </div></div>
    )
  }

  const suggestions = index && matches.length === 0 && query ? suggestFacilities(index, query) : []
  // A town or letter can hide a restaurant the search would otherwise find.
  const elsewhere = index && matches.length === 0 && query.trim() && (place || letter)
    ? filterFacilities(index, query, '', '').length : 0
  const shown = matches.slice(0, limit)
  const coverage = coverageOf(meta)
  const stale = isStale(meta)
  // "What is here so far" goes right after "What is included".
  const how = coverage
    ? [...howItWorks.slice(0, 2), COVERAGE.how(coverage.count, coverage.since), ...howItWorks.slice(2)]
    : howItWorks
  const hasBrowse = (SHOW_PLACE_FILTER && places.length > 1) || (SHOW_LETTER_BAR && letters.length > 1)
  const more = Math.min(MAX_RESULTS, matches.length - shown.length)
  return (
    <div ref={rootRef} className={`page${picked ? ' has-selection' : ''}`}>
      <div className="wrap">
        {meta && meta.demo && (
          <div className="demo-banner">Demonstration data. Every restaurant, address and inspection result on this page is invented.</div>
        )}

        <Flag />
        <header className="masthead">
          <h1>Restaurant inspections</h1>
          <p>{DEK}</p>
        </header>
        {stale && (
          <p className="stale" role="note">
            {STALE.body(apDate(meta.last_added))}{' '}
            <a href={SOURCE_URL} target="_blank" rel="noopener">{STALE.county}</a>.
          </p>
        )}

        <div className="columns">
          <div className="search-col">
            <label htmlFor="q">Search by restaurant name</label>
            <input id="q" ref={inputRef} type="search" value={query} placeholder="Start typing a name"
              autocomplete="off" spellcheck={false} aria-describedby="q-hint"
              onInput={(e) => setQuery(e.target.value)} onKeyDown={onInputKey} />
            <div id="q-hint" className="hint">{SEARCH_HINT}</div>
            {hasBrowse && (
              <button type="button" className="browse-toggle" aria-expanded={browseOpen} aria-controls="browse"
                onClick={() => setBrowseOpen(!browseOpen)}>
                {BROWSE.label}{!browseOpen && (place || letter) ? `: ${[place, letter].filter(Boolean).join(', ')}` : ''}
              </button>
            )}
            <div id="browse" className="browse" hidden={!browseOpen}>
            {SHOW_PLACE_FILTER && places.length > 1 && (
              <>
                <div className="places" role="group" aria-label={PLACE_FILTER.label} aria-describedby="place-hint">
                  <button type="button" aria-pressed={!place} onClick={() => setPlace('')}>{PLACE_FILTER.all}</button>
                  {places.map((p) => (
                    <button type="button" key={p} aria-pressed={p === place}
                      onClick={() => setPlace(p === place ? '' : p)}>{p}</button>
                  ))}
                </div>
                <div id="place-hint" className="hint">{PLACE_FILTER.hint}</div>
              </>
            )}
            {SHOW_LETTER_BAR && letters.length > 1 && (
              <div className="letters" role="group" aria-label="Jump to names starting with">
                {letters.map((l) => (
                  <button type="button" key={l} aria-pressed={l === letter}
                    aria-label={l === '#' ? 'Names starting with a number' : `Names starting with ${l}`}
                    onClick={() => setLetter(l === letter ? '' : l)}>{l}</button>
                ))}
              </div>
            )}
            </div>
            <div className="count" role="status">
              {index ? `${matches.length} of ${index.length} restaurants, A to Z` : 'Loading…'}
            </div>
            {!index && <div className="results" aria-hidden="true"><div className="skeleton" /><div className="skeleton" /><div className="skeleton" /></div>}
            <div className="results" ref={resultsRef} onKeyDown={onListKey}>
              {shown.map((f) => (
                <button type="button" key={f.id} className="result"
                  aria-pressed={f.id === pickedId} onClick={() => pick(f.id)}>
                  <span className="result-name"><Marked text={f.name} query={query} /></span>
                  <span className="result-addr"><Marked text={f.address} query={query} /></span>
                  {SHOW_STATUS_IN_RESULTS && (
                    <span className="result-status">
                      {statusSentence(f.status)}
                      {f.status && <span className="result-date"> Inspected {apDate(f.status.date)}.</span>}
                    </span>
                  )}
                </button>
              ))}
              {index && matches.length === 0 && elsewhere > 0 && (
                <>
                  <p className="notice">{NO_MATCH.narrowed(place, letter, elsewhere)}</p>
                  <button type="button" className="toggle" onClick={() => { setLetter(''); setPlace('') }}>
                    {NO_MATCH.widen}
                  </button>
                </>
              )}
              {index && matches.length === 0 && elsewhere === 0 && (
                <div className="notice">
                  <p>{NO_MATCH.body}{query.trim() && <span className="notice-scope"> {NO_MATCH.scope}</span>}</p>
                  {coverage && query.trim() && (
                    <p className="coverage-miss">
                      {COVERAGE.soFar(coverage.count, coverage.since)} {COVERAGE.missing}{' '}
                      <a href={SOURCE_URL} target="_blank" rel="noopener">{COVERAGE.county}</a>.
                    </p>
                  )}
                </div>
              )}
              {index && matches.length === 0 && elsewhere === 0 && suggestions.length > 0 && (
                <div className="suggest">
                  <span>Did you mean</span>
                  {suggestions.map((f) => (
                    <button type="button" key={f.id} className="toggle" onClick={() => { setLetter(''); setPlace(''); setQuery(f.name) }}>
                      {f.name}
                    </button>
                  ))}
                </div>
              )}
              {index && matches.length === 0 && elsewhere === 0 && (query || letter || place) && (
                <button type="button" className="toggle" onClick={() => { setQuery(''); setLetter(''); setPlace(''); inputRef.current.focus() }}>
                  Clear the search
                </button>
              )}
              {coverage && index && matches.length > 0 && more <= 0 && !query.trim() && (
                <p className="coverage">{COVERAGE.soFar(coverage.count, coverage.since)}</p>
              )}
              {more > 0 && (
                <>
                  <p className="notice">Showing the first {shown.length} of {matches.length}, A to Z. Type more of the name to narrow the list.</p>
                  <button type="button" className="toggle" onClick={() => setLimit(limit + MAX_RESULTS)}>
                    Show the next {more}
                  </button>
                </>
              )}
            </div>
          </div>

          <article className="detail" ref={detailRef} tabIndex={-1} aria-label={picked ? `Inspection record for ${picked.name}` : 'Inspection record'}>
            {picked && (
              <button type="button" className="back" onClick={() => pick('')}>Back to search</button>
            )}
            {!picked && <EmptyDetail unknown={Boolean(index && pickedId)} />}
            {!picked && SHOW_GLANCE && <Glance getJson={getJson} smallMonth={meta ? meta.small_month : 0} />}
            {picked && !detail && !detailFailed && (
              <div className="record-skeleton" role="status">
                <span className="sr-only">Loading the record for {picked.name}…</span>
                <div className="skeleton sk-title" /><div className="skeleton sk-line" />
                <div className="skeleton sk-status" /><div className="skeleton sk-item" />
              </div>
            )}
            {picked && detailFailed && (
              <div className="empty" role="alert">
                <h2>{picked.name}</h2>
                <p>This record could not be loaded. Check your connection and try again.</p>
                <button type="button" className="toggle" onClick={() => setAttempt(attempt + 1)}>Try again</button>
              </div>
            )}
            {picked && detail && <Detail key={detail.id} facility={detail} threshold={meta.streak_threshold} />}
            {picked && detail && (
              <button type="button" className="back back-end" onClick={() => pick('')}>Back to search</button>
            )}
            <Categories />
          </article>
        </div>

        <details className="how">
          <summary>How this lookup works</summary>
          <ul>
            {how.map(([lead, text], n) => (
              <li key={lead}>
                <strong>{lead}</strong> {text}
                {n === how.length - 1 && <> <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.</>}
              </li>
            ))}
          </ul>
        </details>

        <footer>
          <img src={badgeUrl} alt="" width="44" height="44" />
          <div>
            <p>
              Source: <a href={SOURCE_URL} target="_blank" rel="noreferrer">Marathon County Health Department inspection reports</a>.
              {' '}{FOOTER.labels}
              {meta && <> Last updated {apDate(meta.updated)}.</>}
            </p>
            <p>{FOOTER.nonAffiliation}</p>
            <p>Owners with a question about their record can write to <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> or {CONTACT_POST}.</p>
            <p className="concern">{FOOTER.concern} <a href={COUNTY_FOOD_URL} target="_blank" rel="noopener">{FOOTER.concernLink}</a>.</p>
            <p>Wausau Pilot &amp; Review · {CONTACT_PHONE}</p>
          </div>
        </footer>
      </div>
    </div>
  )
}

/** WPR's flag: seal, wordmark, tagline, thick-over-thin rule. Same on every WPR tool. */
function Flag() {
  return (
    <div className="flag">
      <a href={WPR_URL} target="_blank" rel="noreferrer">
        <img className="flag-badge" src={badgeUrl} alt="" width="52" height="52" />
        <img className="flag-wordmark" src={wordmarkUrl} alt="Wausau Pilot &amp; Review" width="640" height="82" />
      </a>
      <div className="flag-tagline">Where Locals Look First For News</div>
    </div>
  )
}

function EmptyDetail({ unknown }) {
  return (
    <div className="empty">
      <h2>{(unknown ? UNKNOWN_RECORD : EMPTY).title}</h2>
      <p>{(unknown ? UNKNOWN_RECORD : EMPTY).body}</p>
    </div>
  )
}

const visitKey = (i) => `${i.date}-${i.type}`

function Detail({ facility, threshold }) {
  const [coreOpen, setCoreOpen] = useState(false)
  const [openVisits, setOpenVisits] = useState(() => new Set())
  const historyRef = useRef(null)

  function toggleVisit(i) {
    const next = new Set(openVisits)
    if (!next.delete(visitKey(i))) next.add(visitKey(i))
    setOpenVisits(next)
  }

  /** From the timeline: open that visit (if it has details) and bring it into view. */
  function goToVisit(i) {
    if (i.violations.length + i.corrected_violations.length > 0) {
      setOpenVisits(new Set(openVisits).add(visitKey(i)))
    }
    requestAnimationFrame(() => {
      // The reader may have moved to another record before this frame ran.
      const row = historyRef.current
        && historyRef.current.querySelector(`[data-visit="${visitKey(i)}"]`)
      if (!row) return
      const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      row.scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' })
      row.focus({ preventScroll: true })
    })
  }
  const status = facility.status
  const routine = status
    && facility.inspections.find((i) => i.type === 'Routine' && i.date === status.date)
  const followUp = status && status.follow_up
    && facility.inspections.find((i) => i.type === 'Follow Up' && i.date === status.follow_up.date)
  const items = routine ? routine.violations.filter((v) => v.category !== 'Core') : []
  const core = routine ? routine.violations.filter((v) => v.category === 'Core') : []
  const complexity = (routine || facility.inspections[0] || {}).complexity

  return (
    <div className="record">
      <div className="head">
        <h2>{facility.name}</h2>
        <div className="addr">{facility.address}</div>
        <div className="meta">{facility.type}{complexity ? ` · Complexity: ${complexity}` : ''}</div>
      </div>

      <div className="status">
        <div className="status-label">
          {status ? `Most recent routine inspection · ${apDate(status.date)}` : 'Most recent routine inspection'}
        </div>
        {status && ageOf(status.date) && <div className="status-age">Inspected {ageOf(status.date)}</div>}
        <p className="status-sentence">{statusSentence(status)}</p>
        {status && status.clean_streak >= threshold && (
          <div className="streak">{streakLabel(status.clean_streak)}</div>
        )}
        <p className="muted">{CAUTION}</p>
      </div>

      {facility.notes && facility.notes.map((n) => (
        <aside className="ed-note" key={n.date + n.text}>
          <div className="status-label">{NOTE_LABEL} · {apDate(n.date)}</div>
          <p>{n.text}</p>
        </aside>
      ))}

      {SHOW_OWNER_REPLIES && (facility.replies || []).map((r) => (
        <aside className="reply" key={r.received + r.about} aria-label={REPLY.label}>
          <div className="status-label">{REPLY.label} · received {apDate(r.received)}</div>
          <blockquote>{r.text.split(/\n\s*\n/).map((part, n) => <p key={n}>{part}</p>)}</blockquote>
          <div className="reply-from">{r.from}, about the {apDate(r.about)} inspection</div>
          <p className="muted">{REPLY.note}</p>
        </aside>
      ))}

      {items.length > 0 && (
        <section className="items">
          <h3>What the inspector recorded</h3>
          {items.map((v) => <Item key={`${v.item}-${v.code}`} violation={v} tags={violationTags(v, routine, followUp)} />)}
        </section>
      )}

      {core.length > 0 && (
        <section className="core">
          <button type="button" className="toggle" aria-expanded={coreOpen} onClick={() => setCoreOpen(!coreOpen)}>
            {coreOpen ? 'Hide' : 'Show'} facilities and maintenance ({core.length} {core.length === 1 ? 'item' : 'items'})
          </button>
          <p className="muted">{CORE_NOTE}</p>
          {/* Always in the page so a printed record is complete; hidden on screen until opened. */}
          <h3 className="print-only">Facilities and maintenance</h3>
          <ul className={coreOpen ? undefined : 'print-only'}>
            {core.map((v) => (
              <li key={`${v.item}-${v.code}`}>
                {v.observation}
                <Tags tags={violationTags(v, routine, followUp)} />
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="history" ref={historyRef}>
        <h3>Inspection history</h3>
        {SHOW_TIMELINE && <Timeline inspections={facility.inspections} onOpen={goToVisit} />}
        {facility.inspections.length === 0 && <p className="muted">The county lists no inspections for this license.</p>}
        {facility.inspections.map((i) => (
          <HistoryRow key={visitKey(i)} inspection={i}
            open={openVisits.has(visitKey(i))} onToggle={() => toggleVisit(i)} />
        ))}
        <p className="muted">{HISTORY_NOTE}</p>
      </section>

      <div className="actions">
        <CopyLink id={facility.id} />
        <button type="button" className="toggle" onClick={() => window.print()}>Print this record</button>
      </div>

      <p className="print-only print-foot">
        {PRINT_FOOT} {`${window.location.origin}${window.location.pathname}#${encodeURIComponent(facility.id)}`}
      </p>

      <aside className="owner">
        <strong>{OWNER_NOTE.lead}</strong> {SHOW_OWNER_REPLIES && <>{REPLY.invite} </>}{OWNER_NOTE.body} <a href={`mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(`Inspection record: ${facility.name}`)}`}>{CONTACT_EMAIL}</a>.
      </aside>
    </div>
  )
}

function Item({ violation: v, tags }) {
  const rule = SHOW_RULE_EXPLAINERS ? explainRule(v.code) : null
  return (
    <div className="item">
      <div className="item-top">
        <RuleIcon code={v.code} />
        <div>
          <div className="item-cat">{categoryLabel(v.category)}</div>
          <div className="item-title">{v.title}</div>
          <div className="item-meta">Food code {v.code}</div>
        </div>
      </div>
      {rule && <p className="rule"><span>What this rule covers</span> {rule.covers}</p>}
      <p>{v.observation}</p>
      {v.correction && <p className="correction"><strong>Correction:</strong> {v.correction}</p>}
      <Tags tags={tags} />
    </div>
  )
}

/** One past inspection. Opens to show what that visit recorded, in the same form. */
function HistoryRow({ inspection: i, open, onToggle }) {
  const count = i.violations.length + i.corrected_violations.length
  const when = `${apDate(i.date)} · ${typeLabel(i.type)}`
  return (
    <div className="history-row" data-visit={visitKey(i)} tabIndex={-1}>
      <span className="history-when">{when}</span>
      <span className="history-what">
        {historySummary(i)}
        {i.report_url && <> · <a href={i.report_url} target="_blank" rel="noreferrer">County report</a></>}
      </span>
      {count > 0 && (
        <button type="button" className="history-toggle" aria-expanded={open}
          aria-label={`${open ? 'Hide' : 'Show'} details for ${when}`} onClick={onToggle}>
          {open ? 'Hide details' : 'Show details'}
        </button>
      )}
      {open && (
        <div className="history-detail">
          {i.violations.map((v) => <Item key={`o-${v.item}-${v.code}`} violation={v} tags={violationTags(v, i, null)} />)}
          {i.corrected_violations.length > 0 && (
            <>
              <h4>Earlier items the inspector found corrected at this visit</h4>
              {i.corrected_violations.map((v) => (
                <Item key={`c-${v.item}-${v.code}`} violation={v} tags={[]} />
              ))}
            </>
          )}
        </div>
      )}
    </div>
  )
}

function CopyLink({ id }) {
  const [copied, setCopied] = useState(false)
  const url = recordLink(id)
  async function copy() {
    try {
      await navigator.clipboard.writeText(url)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      window.prompt('Copy this link:', url)
    }
  }
  return (
    <button type="button" className="toggle" onClick={copy}>
      <span role="status">{copied ? 'Link copied' : 'Copy link to this record'}</span>
    </button>
  )
}

/** Text with the typed words marked. The text itself is never altered. */
function Marked({ text, query }) {
  if (!query.trim()) return text
  return markMatches(text, query).map((part, i) => (
    part.hit ? <mark key={i}>{part.text}</mark> : part.text))
}

function Tags({ tags }) {
  if (tags.length === 0) return null
  return <div className="tags">{tags.map((t) => <span className="tag" key={t}>{t}</span>)}</div>
}

function Categories() {
  return (
    <section className="categories">
      <Kitchen />
      {GUIDE.slice(1).map((group) => (
        <div className="guide-group" key={group.heading}>
          <h3>{group.heading}</h3>
          {group.items.map(([lead, text]) => (
            <div key={lead || text}>{lead && <strong>{lead} </strong>}{text}</div>
          ))}
        </div>
      ))}
    </section>
  )
}