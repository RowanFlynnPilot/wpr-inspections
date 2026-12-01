import { describe, expect, it } from 'vitest'
import { filterFacilities, normalize, withSearchKeys } from './search.js'

const list = withSearchKeys([
  { id: 'a', name: '19TH HOLE TAVERN', address: '1821 GRAND AV, SCHOFIELD WI 54476' },
  { id: 'b', name: "Halvorsen's Supper Club", address: '9100 Sample Rd, Marathon' },
  { id: 'c', name: 'Larkspur Café', address: '120 Sample St, Wausau' },
  { id: 'd', name: 'PB & J DINER', address: '5 MAIN ST, WAUSAU WI 54401' },
])
const ids = (q) => filterFacilities(list, q).map((f) => f.id)

describe('normalize', () => {
  it('ignores case, accents, apostrophes and punctuation', () => {
    expect(normalize("Halvorsen's Café, No. 2")).toBe('halvorsens cafe no 2')
    expect(normalize('PB & J')).toBe('pb and j')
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
