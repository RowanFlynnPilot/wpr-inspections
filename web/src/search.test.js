import { describe, expect, it } from 'vitest'
import {
  filterFacilities, lettersIn, letterOf, markMatches, normalize, placesIn, withSearchKeys,
} from './search.js'

const list = withSearchKeys([
  { id: 'a', name: '19TH HOLE TAVERN', address: '1821 GRAND AV, SCHOFIELD WI 54476' },
  { id: 'b', name: "Halvorsen's Supper Club", address: '9100 Sample Rd, Marathon' },
  { id: 'c', name: 'Larkspur Café', address: '120 Sample St, Wausau' },
  { id: 'd', name: 'PB & J DINER', address: '5 MAIN ST, WAUSAU WI 54401' },
])
const ids = (q) => filterFacilities(list, q).map((f) => f.id)

describe('place filter', () => {
  const towns = [
    { id: 'a', name: 'Alpha', address: '1 A St, Wausau', place: 'Wausau' },
    { id: 'b', name: 'Beta', address: '2 B St, Weston', place: 'Weston' },
    { id: 'c', name: 'Cedar', address: '3 C St, Wausau', place: 'Wausau' },
    { id: 'd', name: 'Delta', address: 'odd address', place: null },
  ]
  const keyed = withSearchKeys(towns)
  it('lists communities A to Z and skips records without one', () => {
    expect(placesIn(keyed)).toEqual(['Wausau', 'Weston'])
  })
  it('narrows without reordering and combines with search and letter', () => {
    expect(filterFacilities(keyed, '', '', 'Wausau').map((f) => f.id)).toEqual(['a', 'c'])
    expect(filterFacilities(keyed, 'ced', '', 'Wausau').map((f) => f.id)).toEqual(['c'])
    expect(filterFacilities(keyed, '', 'A', 'Weston')).toEqual([])
  })
})

describe('normalize', () => {
  it('ignores case, accents, apostrophes and punctuation', () => {
    expect(normalize("Halvorsen's Café, No. 2")).toBe('halvorsens cafe no 2')
    expect(normalize('PB & J')).toBe('pb and j')
  })
})

describe('A-Z bar', () => {
  it('buckets by first letter, digits under #', () => {
    expect(letterOf('19TH HOLE TAVERN')).toBe('#')
    expect(letterOf("'Til Dawn Diner")).toBe('T')
    expect(letterOf('Émile Bistro')).toBe('E')
    expect(lettersIn(list)).toEqual(['#', 'H', 'L', 'P'])
  })
  it('combines with typed words and keeps order', () => {
    expect(filterFacilities(list, '', 'L').map((f) => f.id)).toEqual(['c'])
    expect(filterFacilities(list, 'wausau', 'P').map((f) => f.id)).toEqual(['d'])
    expect(filterFacilities(list, 'wausau', 'H')).toEqual([])
  })
})

describe('markMatches', () => {
  const hits = (text, q) => markMatches(text, q).filter((p) => p.hit).map((p) => p.text)
  it('marks typed words where they start a word', () => {
    expect(hits('19TH HOLE TAVERN', 'hole tav')).toEqual(['HOLE', 'TAV'])
    expect(hits('1821 GRAND AV', 'rand')).toEqual([])
  })
  it('returns the text whole and unchanged in pieces', () => {
    const parts = markMatches('Larkspur Café', 'lark')
    expect(parts.map((p) => p.text).join('')).toBe('Larkspur Café')
    expect(markMatches('Anything', '  ')).toEqual([{ text: 'Anything', hit: false }])
  })
  it('treats typed punctuation as plain text', () => {
    expect(hits('A (B) C', '(b')).toEqual(['(B'])
    expect(() => markMatches('x', '[')).not.toThrow()
  })
})

describe('filterFacilities', () => {
  it('returns everything, in order, for an empty query', () => {
    expect(ids('')).toEqual(['a', 'b', 'c', 'd'])
    expect(ids('   ')).toEqual(['a', 'b', 'c', 'd'])
  })
  it('matches names without needing the apostrophe or accent', () => {
    expect(ids('halvorsens')).toEqual(['b'])
    expect(ids('HALVORSEN’S')).toEqual(['b'])
    expect(ids('cafe')).toEqual(['c'])
  })
  it('matches street and town', () => {
    expect(ids('grand')).toEqual(['a'])
    expect(ids('wausau')).toEqual(['c', 'd'])
  })
  it('needs every word, in any order', () => {
    expect(ids('tavern 19th')).toEqual(['a'])
    expect(ids('tavern wausau')).toEqual([])
  })
  it('matches from the start of a word only', () => {
    expect(ids('gra')).toEqual(['a'])
    expect(ids('rand')).toEqual([])
  })
  it('keeps the list order it was given', () => {
    expect(ids('s')).toEqual(['a', 'b', 'c', 'd'])
  })
})
