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
export function filterFacilities(facilities, query) {
  const words = normalize(query).split(' ').filter(Boolean)
  if (words.length === 0) return facilities
  return facilities.filter((f) => words.every((w) => f.key.includes(` ${w}`)))
}
