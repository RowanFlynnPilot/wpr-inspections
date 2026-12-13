import { describe, expect, it } from 'vitest'
import { RULES } from './glossary.js'
import { FAMILIES, familyOf } from './ruleFamily.js'

describe('familyOf', () => {
  it('gives every section WPR has a note for a picture of its own subject', () => {
    for (const section of Object.keys(RULES)) {
      const family = familyOf(section)
      expect(FAMILIES, section).toContain(family)
      expect(family, section).not.toBe('rule')
    }
  })

  it('reads the section out of the county code string', () => {
    expect(familyOf('3-501.16 (A) (2) AND (B)')).toBe('temperature')
    expect(familyOf('2-301.14')).toBe('hands')
    expect(familyOf('6-501.111')).toBe('pest')
    expect(familyOf('4-601.11 (A)')).toBe('clean')
  })

  it('falls back by chapter, then to a plain rule picture', () => {
    expect(familyOf('6-999.99')).toBe('building')
    expect(familyOf('9-101.11')).toBe('rule')
    expect(familyOf('not a code')).toBe('rule')
    expect(familyOf('')).toBe('rule')
  })
})
