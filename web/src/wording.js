// Every reader-facing sentence about an inspection is built here, from the
// status the build step computed and the labels the county recorded.
// Pure functions: no fetch, no DOM.

import { PF_ONLY_WORDING } from './config.js'

const MONTHS = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June',
  'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.']
const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']

/** '2026-09-22' -> 'Sept. 22, 2026'. With sameYearAs, the year is dropped if it matches. */
export function apDate(iso, sameYearAs) {
  const [year, month, day] = iso.split('-').map(Number)
  const short = `${MONTHS[month - 1]} ${day}`
  return sameYearAs && sameYearAs.slice(0, 4) === iso.slice(0, 4) ? short : `${short}, ${year}`
}

const FULL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December']

/** '2026-11' -> 'November 2026' */
export function monthName(month) {
  const [year, number] = month.split('-').map(Number)
  return `${FULL_MONTHS[number - 1]} ${year}`
}

/**
 * True when no record has been added for longer than the build allows
 * (meta.stale_after_days; 0 or missing means never say so).
 */
export function isStale(meta, today = new Date()) {
  if (!meta || !meta.last_added || !(meta.stale_after_days > 0)) return false
  const [y, m, d] = meta.last_added.split('-').map(Number)
  const days = Math.floor((Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) - Date.UTC(y, m - 1, d)) / 86400000)
  return days > meta.stale_after_days
}

/** True when a month has inspections, but too few for a percentage to be fair. */
export function isSmallMonth(inspections, smallMonth) {
  return inspections > 0 && inspections < (smallMonth || 0)
}

/** A month's share as "72%", or as "2 of 5" when the month is small. */
export function shareLabel(share, inspections, smallMonth) {
  return isSmallMonth(inspections, smallMonth)
    ? `${Math.round(share * inspections)} of ${inspections}`
    : `${Math.round(share * 100)}%`
}

/** '2026-09-22' -> 'Sept. 2026', for tight spaces such as the timeline. */
export function apMonthYear(iso) {
  const [year, month] = iso.split('-').map(Number)
  return `${MONTHS[month - 1]} ${year}`
}

/** "3 routine, 1 follow-up" from the monthly summary's counts by type. */
export function typeBreakdown(byType) {
  const parts = Object.entries(byType).map(([type, n]) => `${countWord(n)} ${typeLabel(type).toLowerCase()}`)
  return parts.length < 2 ? parts.join('') : `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}`
}

/** 'That month had 17 inspections: one follow-up and 16 routine.' One kind is said once. */
export function monthLine(total, byType) {
  const kinds = Object.entries(byType).filter(([, n]) => n > 0)
  if (kinds.length === 1) {
    const kind = typeLabel(kinds[0][0]).toLowerCase()
    const noun = kind === 'pre-inspection' ? kind : `${kind} inspection`
    return `That month had ${countWord(total)} ${noun}${total === 1 ? '' : 's'}.`
  }
  return `That month had ${countWord(total)} ${total === 1 ? 'inspection' : 'inspections'}: ${typeBreakdown(byType)}.`
}

export function countWord(n, capital = false) {
  const word = n < 10 ? WORDS[n] : String(n)
  return capital ? word[0].toUpperCase() + word.slice(1) : word
}

const plural = (n, one, many) => `${n === 1 ? one : many}`

function followUpSentence(status) {
  const f = status.follow_up
  const lead = `A follow-up inspection ${apDate(f.date, status.date)} found`
  if (f.outcome === 'PRIORITY_PRESENT') return `${lead} a priority violation.`
  if (f.outcome === 'NO_PRIORITY') return `${lead} no priority violations.`
  if (status.priority > 0) return `${lead} ${status.priority === 1 ? 'it' : 'them'} corrected.`
  return `${lead} nothing outstanding.`
}

function foundationSentence(status) {
  const n = status.priority_foundation
  let text = `${countWord(n, true)} ${plural(n, PF_ONLY_WORDING.one, PF_ONLY_WORDING.many)}`
  if (status.foundation_corrected === n) {
    text += n === 1 ? ', corrected during the inspection' : ', all corrected during the inspection'
  } else if (status.foundation_correct_by) {
    text += `, due for correction by ${apDate(status.foundation_correct_by, status.date)}`
  }
  return `${text}.`
}

function prioritySentences(status) {
  const n = status.priority
  const noun = `${countWord(n, true)} priority ${plural(n, 'violation', 'violations')}`
  const allCorrected = status.priority_corrected === n

  if (status.status === 'PRIORITY_CORRECTED') {
    if (n === 1 && status.has_repeat_priority) {
      return [`${noun}, which the inspector marked as a repeat.`,
        'It was corrected during the inspection.']
    }
    const out = [`${noun}, ${n === 1 ? '' : 'all '}corrected during the inspection.`]
    if (status.has_repeat_priority) out.push('The inspector marked at least one as a repeat.')
    return out
  }

  // PRIORITY_FOLLOWUP with at least one Priority item.
  if (status.follow_up) {
    const found = `${plural(n, 'was', 'were')} found ${apDate(status.date, status.follow_up.date)}.`
    // The county's REPEAT label is never dropped, whatever came later.
    if (n === 1 && status.has_repeat_priority) {
      return [`${noun}, which the inspector marked as a repeat, ${found}`]
    }
    return status.has_repeat_priority
      ? [`${noun} ${found}`, 'The inspector marked at least one as a repeat.']
      : [`${noun} ${found}`]
  }
  const out = [n === 1 && status.has_repeat_priority
    ? `${noun}, which the inspector marked as a repeat.`
    : `${noun}.`]
  if (n > 1 && status.has_repeat_priority) out.push('The inspector marked at least one as a repeat.')
  if (status.reinspection_required) {
    out.push('The county required a follow-up inspection.')
  } else if (!allCorrected) {
    out.push(n === 1 ? 'It was not marked corrected during the inspection.'
      : 'Not all were marked corrected during the inspection.')
  }
  return out
}

/** The one status sentence (sometimes two or three) for a facility. */
export function statusSentence(status) {
  if (!status) return 'No routine inspection on record yet.'
  let parts
  switch (status.status) {
    case 'CLEAN':
      parts = ['No violations found.']
      break
    case 'CORE_ONLY':
      parts = ['No priority violations.']
      break
    case 'PF_ONLY':
      parts = [PF_ONLY_WORDING.lead, foundationSentence(status)]
      break
    case 'PRIORITY_CORRECTED':
      parts = prioritySentences(status)
      break
    case 'PRIORITY_FOLLOWUP':
      parts = status.priority > 0
        ? prioritySentences(status)
        : ['No priority violations.',
          ...(status.follow_up ? [] : ['The county required a follow-up inspection.'])]
      break
    default:
      throw new Error(`Unknown status: ${status.status}`)
  }
  if (status.follow_up) parts.push(followUpSentence(status))
  return parts.join(' ')
}

export function streakLabel(n) {
  return `${countWord(n, true)} routine inspections in a row with no priority violations`
}

const ofCategory = (inspection, category) =>
  inspection.violations.filter((v) => v.category === category)

/** One line for the inspection history list. */
export function historySummary(inspection) {
  const priority = ofCategory(inspection, 'Priority')
  const foundation = ofCategory(inspection, 'Priority Foundation').length
  const core = ofCategory(inspection, 'Core').length
  const earlier = inspection.corrected_violations.length
  const total = inspection.violations.length

  if (inspection.type === 'Follow Up' && total === 0 && earlier > 0) {
    return `Earlier ${plural(earlier, 'violation', 'violations')} corrected; nothing new found`
  }
  if (total === 0) return 'No violations found'

  const rest = []
  if (foundation) {
    rest.push(priority.length
      ? `${foundation} priority foundation`
      : `${foundation} priority foundation ${plural(foundation, 'item', 'items')}`)
  }
  if (core) rest.push(`${core} core ${plural(core, 'item', 'items')}`)

  let line
  if (priority.length === 0) {
    line = `No priority violations; ${rest.join(', ')}`
  } else {
    const n = priority.length
    const repeats = priority.filter((v) => v.repeat).length
    const corrected = priority.filter((v) => v.corrected_during_inspection).length
    const notes = []
    if (repeats) notes.push(n === 1 ? 'repeat' : `${repeats} marked repeat`)
    if (corrected === n) notes.push('corrected during inspection')
    else if (corrected) notes.push(`${corrected} corrected during inspection`)
    if (inspection.reinspection_required) notes.push('follow-up required')
    line = [`${n} priority${notes.length ? ` (${notes.join(', ')})` : ''}`, ...rest].join(', ')
  }
  if (earlier) line += `; ${earlier} earlier ${plural(earlier, 'item', 'items')} corrected`
  return line
}

export function typeLabel(type) {
  return type === 'Follow Up' ? 'Follow-up' : type
}

/** Labels shown on one violation. Each restates a label in the county record. */
export function violationTags(violation, inspection, followUp) {
  const tags = []
  if (violation.repeat) tags.push('Marked repeat by inspector')
  if (violation.corrected_during_inspection) tags.push('Corrected during inspection')
  if (violation.correct_by) tags.push(`Correct by ${apDate(violation.correct_by)}`)
  const fixedLater = followUp && followUp.corrected_violations.some(
    (c) => c.item === violation.item && c.code === violation.code)
  if (fixedLater) tags.push(`Found corrected at follow-up, ${apDate(followUp.date, inspection.date)}`)
  return tags
}

export function categoryLabel(category) {
  return category === 'Priority Foundation' ? 'Priority foundation' : category
}

/**
 * How long ago a date was, in plain words: 'today', '3 days ago',
 * 'about 5 weeks ago', 'about 9 months ago', 'more than 2 years ago'.
 * A reader should see at once when a record is old.
 */
export function ageOf(iso, today = new Date()) {
  const [year, month, day] = iso.split('-').map(Number)
  const then = Date.UTC(year, month - 1, day)
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate())
  const days = Math.round((now - then) / 86400000)
  if (days < 0) return ''
  if (days === 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 14) return `${countWord(days)} days ago`
  if (days < 61) return `about ${countWord(Math.round(days / 7))} weeks ago`
  const months = (today.getFullYear() - year) * 12 + (today.getMonth() + 1 - month) - (today.getDate() < day ? 1 : 0)
  if (months < 12) return `about ${countWord(months)} months ago`
  if (months < 24) return months === 12 ? 'a year ago' : 'more than a year ago'
  return `more than ${countWord(Math.floor(months / 12))} years ago`
}
