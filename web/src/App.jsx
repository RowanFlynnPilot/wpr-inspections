import { useEffect, useMemo, useRef, useState } from 'react'
import badgeUrl from './assets/wpr-typewriter-badge.png'
import wordmarkUrl from './assets/wpr-wordmark.png'
import {
  CONTACT_EMAIL, CONTACT_PHONE, CONTACT_POST, MAX_RESULTS, SHOW_GLANCE, SHOW_LETTER_BAR,
  SHOW_RULE_EXPLAINERS, SHOW_STATUS_IN_RESULTS, SHOW_TIMELINE, SOURCE_URL, WPR_URL,
} from './config.js'
import Glance from './Glance.jsx'
import Timeline from './Timeline.jsx'
import { explainRule } from './glossary.js'
import {
  filterFacilities, lettersIn, markMatches, suggestFacilities, withSearchKeys,
} from './search.js'
import { getJson, usePostHeight } from './shared.js'
import {
  apDate, categoryLabel, historySummary, statusSentence, streakLabel, typeLabel, violationTags,
} from './wording.js'

const BASE_TITLE = document.title

const idFromHash =() => decodeURIComponent(window.location.hash.slice(1))

export default function App() {
  const [index, setIndex] = useState(null)
  const [meta, setMeta] = useState(null)
  const [failed, setFailed] = useState(false)
  const [query, setQuery] = useState('')
  const [pickedId, setPickedId] = useState(idFromHash)
  const [detail, setDetail] = useState(null)
  const [detailFailed, setDetailFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [letter, setLetter] = useState('')
  const [limit, setLimit] = useState(MAX_RESULTS)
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
    () => (index ? filterFacilities(index, query, letter) : []), [index, query, letter])
  useEffect(() => setLimit(MAX_RESULTS), [query, letter])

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
  const shown = matches.slice(0, limit)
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
          <p>Look up a Marathon County restaurant to see what health inspectors found on their most recent visit, in the county's own terms.</p>
        </header>

        <div className="columns">
          <div className="search-col">
            <label htmlFor="q">Search by restaurant name</label>
            <input id="q" ref={inputRef} type="search" value={query} placeholder="Start typing a name"
              autoComplete="off" spellCheck={false} aria-describedby="q-hint"
              onChange={(e) => setQuery(e.target.value)} onKeyDown={onInputKey} />
            <div id="q-hint" className="hint">A street or town works too.</div>
            {SHOW_LETTER_BAR && letters.length > 1 && (
              <div className="letters" role="group" aria-label="Jump to names starting with">
                {letters.map((l) => (
                  <button type="button" key={l} aria-pressed={l === letter}
                    aria-label={l === '#' ? 'Names starting with a number' : `Names starting with ${l}`}
                    onClick={() => setLetter(l === letter ? '' : l)}>{l}</button>
                ))}
              </div>
            )}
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
              {index && matches.length === 0 && (
                <p className="notice">No restaurant matches that search. Check the spelling, or try one word of the name.</p>
              )}
              {index && matches.length === 0 && suggestions.length > 0 && (
                <div className="suggest">
                  <span>Did you mean</span>
                  {suggestions.map((f) => (
                    <button type="button" key={f.id} className="toggle" onClick={() => { setLetter(''); setQuery(f.name) }}>
                      {f.name}
                    </button>
                  ))}
                </div>
              )}
              {index && matches.length === 0 && (query || letter) && (
                <button type="button" className="toggle" onClick={() => { setQuery(''); setLetter(''); inputRef.current.focus() }}>
                  Clear the search
                </button>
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

          <article className="detail" ref={detailRef} tabIndex={-1} aria-label="Inspection record">
            {picked && (
              <button type="button" className="back" onClick={() => pick('')}>Back to search</button>
            )}
            {!picked && <EmptyDetail unknown={Boolean(index && pickedId)} />}
            {!picked && SHOW_GLANCE && <Glance getJson={getJson} />}
            {picked && !detail && !detailFailed && <p className="muted">Loading…</p>}
            {picked && detailFailed && (
              <div className="empty" role="alert">
                <h2>{picked.name}</h2>
                <p>This record could not be loaded. Check your connection and try again.</p>
                <button type="button" className="toggle" onClick={() => setAttempt(attempt + 1)}>Try again</button>
              </div>
            )}
            {picked && detail && <Detail key={detail.id} facility={detail} threshold={meta.streak_threshold} />}
            <Categories />
          </article>
        </div>

        <details className="how">
          <summary>How this lookup works</summary>
          <ul>
            <li><strong>Where it comes from.</strong> Every record is an inspection report the Marathon County Health Department posted on its public portal. Each visit in a restaurant's history links to the county's own report.</li>
            <li><strong>Whose words these are.</strong> The category of each item, and the &ldquo;repeat&rdquo; and &ldquo;corrected during inspection&rdquo; labels, are the inspector's. Wausau Pilot &amp; Review does not add to, soften or reclassify them. Short notes on what a rule covers are ours and are marked as such.</li>
            <li><strong>What it does not do.</strong> There is no score, grade or ranking, and no way to sort restaurants by violations. The list is alphabetical.</li>
            <li><strong>What the status means.</strong> It describes the most recent routine inspection and always shows that inspection's date. A follow-up visit is shown beside it with its own date.</li>
            <li><strong>One license, one record.</strong> History never carries over from a previous owner or license, even at the same address.</li>
            <li><strong>If something looks wrong.</strong> Compare it with the county's report, linked from each visit. If ours differs, tell us at <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.</li>
          </ul>
        </details>

        <footer>
          <img src={badgeUrl} alt="" width="44" height="44" />
          <div>
            <p>
              Source: <a href={SOURCE_URL} target="_blank" rel="noreferrer">Marathon County Health Department inspection reports</a>.
              {' '}Categories and the &ldquo;repeat&rdquo; and &ldquo;corrected&rdquo; labels are the inspector's. Wausau Pilot &amp; Review does not score or rank restaurants.
              {meta && <> Last updated {apDate(meta.updated)}.</>}
            </p>
            <p>Not affiliated with or endorsed by the Marathon County Health Department.</p>
            <p>Owners with a question about their record can write to <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> or {CONTACT_POST}.</p>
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
      <h2>{unknown ? 'That record is not in the lookup' : 'Choose a restaurant'}</h2>
      <p>{unknown
        ? 'The link may be out of date, or the license may have changed. Search by name to find the current record.'
        : 'Search by name, then select a restaurant to see its most recent inspection and its history.'}</p>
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
        <p className="status-sentence">{statusSentence(status)}</p>
        {status && status.clean_streak >= threshold && (
          <div className="streak">{streakLabel(status.clean_streak)}</div>
        )}
        <p className="muted">An inspection records one visit on one day. Conditions can be better or worse on any other day.</p>
      </div>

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
          <p className="muted">Upkeep, cleaning and building items. The food code does not treat these as direct food safety hazards.</p>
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
        <p className="muted">History covers this license only. A restaurant that changed owners or licenses starts a new record.</p>
      </section>

      <div className="actions">
        <CopyLink id={facility.id} />
        <button type="button" className="toggle" onClick={() => window.print()}>Print this record</button>
      </div>

      <aside className="owner">
        <strong>Own or manage this restaurant?</strong> This page repeats what the county's reports say. If it does not match your report, or you have a question about your record, write to <a href={`mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(`Inspection record: ${facility.name}`)}`}>{CONTACT_EMAIL}</a>.
      </aside>
    </div>
  )
}

function Item({ violation: v, tags }) {
  const rule = SHOW_RULE_EXPLAINERS ? explainRule(v.code) : null
  return (
    <div className="item">
      <div className="item-meta">{categoryLabel(v.category)} · Food code {v.code}</div>
      <div className="item-title">{v.title}</div>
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
  const url = `${window.location.origin}${window.location.pathname}#${encodeURIComponent(id)}`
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
      <h3>The county's three categories of violation</h3>
      <div><strong>Priority.</strong> A practice that directly prevents foodborne illness, such as cooking and holding temperatures or handwashing.</div>
      <div><strong>Priority foundation.</strong> Something that supports a priority practice, such as soap at the handwashing sink, a sanitizer test kit or trained staff.</div>
      <div><strong>Core.</strong> General sanitation, upkeep and the condition of the building and equipment.</div>
      <h3>Kinds of visit</h3>
      <div><strong>Routine.</strong> The county's regular inspection of the whole operation. The status shown for a restaurant comes from its most recent one.</div>
      <div><strong>Follow-up.</strong> A return visit to check on items from an earlier inspection.</div>
      <div><strong>Pre-inspection.</strong> An inspection before a license is issued, such as for a new restaurant or a new owner.</div>
      <h3>Complexity</h3>
      <div>Simple, moderate or complex describes how much food preparation a kitchen does. It is part of the license, not a judgment of how the restaurant did.</div>
    </section>
  )
}
