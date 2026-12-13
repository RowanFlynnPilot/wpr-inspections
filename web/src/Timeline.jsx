import { apDate, typeLabel } from './wording.js'

const markerClass = (type) => `marker marker-${type.replace(/\s+/g, '-').toLowerCase()}`

/**
 * Every inspection on this license, oldest to newest, as evenly spaced
 * steps. A marker's shape shows the kind of visit only. It carries no
 * judgment about what was found; selecting one opens that visit below.
 */
export default function Timeline({ inspections, onOpen }) {
  if (inspections.length < 2) return null
  const oldestFirst = [...inspections].reverse()
  const kinds = [...new Set(oldestFirst.map((i) => i.type))]
  return (
    <section className="timeline" aria-label="Inspections over time">
      <ol>
        {oldestFirst.map((i, n) => (
          <li key={`${i.date}-${i.type}`} style={{ '--i': n }}>
            <button type="button" onClick={() => onOpen(i)}>
              <span className={markerClass(i.type)} aria-hidden="true" />
              <span className="timeline-date">{apDate(i.date)}</span>
              {/* Read out with the date, so the spoken name matches what is on screen. */}
              <span className="sr-only">, {typeLabel(i.type)}. Go to this visit.</span>
            </button>
          </li>
        ))}
      </ol>
      <div className="timeline-key" aria-hidden="true">
        {kinds.map((k) => (
          <span key={k}><span className={markerClass(k)} />{typeLabel(k)}</span>
        ))}
      </div>
    </section>
  )
}
