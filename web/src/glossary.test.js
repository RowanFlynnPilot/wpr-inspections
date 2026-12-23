import { describe, expect, it } from 'vitest'
import { explainRule, RULES, sectionOf } from './glossary.js'
import { suggestFacilities, withSearchKeys } from './search.js'
import { apMonthYear, monthName, typeBreakdown } from './wording.js'

describe('rule explainers', () => {
  it('looks a county code up by its section number', () => {
    expect(sectionOf('3-501.16 (A) (2) AND (B)')).toBe('3-501.16')
    expect(sectionOf('4-601.11 (C)')).toBe('4-601.11')
    expect(sectionOf('4-501.114 (A)')).toBe('4-501.114')
    expect(sectionOf('not a code')).toBe(null)
    expect(explainRule('3-501.16 (A) (2) AND (B)').name).toBe('Cold holding')
  })
  it('says nothing when WPR has no note for a section', () => {
    expect(explainRule('9-999.99')).toBe(null)
    expect(explainRule('3-501.1')).toBe(null)   // never a prefix match
  })
  it('every note is a name and one plain sentence, with no severity words', () => {
    for (const [section, [name, covers]] of Object.entries(RULES)) {
      expect(section).toMatch(/^\d-\d{3}\.\d{2,3}$/)
      expect(name.length).toBeGreaterThan(3)
      expect(covers).toMatch(/^[A-Z].*\.$/)
      expect(`${name} ${covers}`).not.toMatch(
        /serious|severe|dangerous|critical|worst|risk|hazard|score|grade/i)
    }
  })
})

describe('did you mean', () => {
  const list = withSearchKeys([
    { id: 'a', name: "Halvorsen's Supper Club", address: '9100 Sample Rd, Marathon' },
    { id: 'b', name: 'Larkspur Cafe', address: '120 Sample St, Wausau' },
    { id: 'c', name: 'Riverbend Noodle House', address: '77 Sample Ct, Wausau' },
  ])
  const ids = (q) => suggestFacilities(list, q).map((f) => f.id)
  it('finds near misses', () => {
    expect(ids('halverson')).toEqual(['a'])
    expect(ids('larkspar')).toEqual(['b'])
    expect(ids('riverbnd noodle')).toEqual(['c'])
  })
  it('offers nothing for unrelated or tiny input', () => {
    expect(ids('pizza')).toEqual([])
    expect(ids('ab')).toEqual([])
  })
  it('keeps the order it was given', () => {
    expect(ids('sampel')).toEqual(['a', 'b', 'c'])
  })
})

describe('glance and timeline wording', () => {
  it('names months and visits', () => {
    expect(monthName('2026-11')).toBe('November 2026')
    expect(apMonthYear('2026-09-22')).toBe('Sept. 2026')
    expect(typeBreakdown({ 'Follow Up': 1, 'Pre-inspection': 1, Routine: 3 }))
      .toBe('one follow-up, one pre-inspection and three routine')
  })
})

describe('paragraphs cited separately', () => {
  it('names hot and cold holding apart, with the same note', () => {
    expect(explainRule('3-501.16 (A) (1)').name).toBe('Hot holding')
    expect(explainRule('3-501.16 (A) (2) AND (B)').name).toBe('Cold holding')
    expect(explainRule('3-501.16').name).toBe('Hot and cold holding')
    expect(explainRule('3-501.16 (A) (1)').covers).toBe(explainRule('3-501.16').covers)
  })
})
