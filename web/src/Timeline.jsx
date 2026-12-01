import { apDate, apMonthYear, typeLabel } from './wording.js'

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
        {oldestFirst.map((i) => (
          <li key={`${i.date}-${i.type}`}>
            <button type="button" onClick={() => onOpen(i)}
              aria-label={`${apDate(i.date)}, ${typeLabel(i.type)}. Go to this visit.`}>
              <span className={`marker marker-${i.type.replace(/\s+/g, '-').toLowerCase()}`} aria-hidden="true" />
              <span className="timeline-date">{apMonthYear(i.date)}</span>
            </button>
          </li>
        ))}
      </ol>
      <div className="timeline-key" aria-hidden="true">
        {kinds.map((k) => (
          <span key={k}><span className={`marker marker-${k.replace(/\s+/g, '-').toLowerCase()}`} />{typeLabel(k)}</span>
        ))}
      </div>
    </section>
  )
}
