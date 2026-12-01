// Search only narrows the A-to-Z list. It never reorders it.

/** Lowercase, strip accents and punctuation: "Halvorsen's Café" -> "halvorsens cafe". */
export function normalize(text) {
  return text
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/['’.]/g, '')
    .replace(/&/g, ' and ')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
}

/** Add a ready-to-search key to each facility once, at load. */
export function withSearchKeys(facilities) {
  return facilities.map((f) => ({ ...f, key: ` ${normalize(`${f.name} ${f.address}`)}` }))
}

/**
 * Facilities whose name or address contains every word typed, as a word
 * start ("gra" finds GRAND AV; "and" does not find GRAND). Input order is kept.
 */
export function filterFacilities(facilities, query, letter = '') {
  const words = normalize(query).split(' ').filter(Boolean)
  if (words.length === 0 && !letter) return facilities
  return facilities.filter((f) =>
    (!letter || letterOf(f.name) === letter) && words.every((w) => f.key.includes(` ${w}`)))
}

/** The A-Z bar's bucket for a name: its first letter, or '#' for digits and symbols. */
export function letterOf(name) {
  const first = normalize(name).charAt(0).toUpperCase()
  return first >= 'A' && first <= 'Z' ? first : '#'
}

/** Buckets that have at least one facility, '#' first, then A to Z. */
export function lettersIn(facilities) {
  return [...new Set(facilities.map((f) => letterOf(f.name)))].sort()
}

/**
 * Split text into [{text, hit}] so the words typed can be marked where they
 * start a word. Display only: a name can match without any part being marked
 * (typing "halvorsens" still finds "Halvorsen's").
 */
export function markMatches(text, query) {
  const words = query.trim().split(/\s+/).filter(Boolean)
    .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  if (words.length === 0) return [{ text, hit: false }]
  const pattern = new RegExp(`(?<![\\p{L}\\p{N}])(${words.join('|')})`, 'giu')
  const parts = []
  let last = 0
  for (const match of text.matchAll(pattern)) {
    if (match.index > last) parts.push({ text: text.slice(last, match.index), hit: false })
    parts.push({ text: match[0], hit: true })
    last = match.index + match[0].length
  }
  if (last < text.length) parts.push({ text: text.slice(last), hit: false })
  return parts
}
