import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { buildDeck, OUTPUT } from '../scripts/copy-deck.mjs'
import * as copy from './copy.js'

describe('copy review sheet', () => {
  it('is up to date with the code (run: npm --prefix web run copy)', () => {
    const committed = readFileSync(OUTPUT, 'utf8').replace(/\r\n/g, '\n')
    expect(committed).toBe(buildDeck())
  })
  it('never lets a status sentence come out broken', () => {
    expect(buildDeck()).not.toMatch(/undefined|NaN|\[object|null/)
  })
})

describe('fixed copy', () => {
  const all = JSON.stringify(copy)
  it('makes no promise of a score, and uses none of its language', () => {
    expect(all).not.toMatch(/\b(worst|best|dirtiest|cleanest|fail(ed|s)?|pass(ed|es)?)\b/i)
  })
  it('says plainly that there is no score or ranking', () => {
    expect(copy.FOOTER.labels).toContain('does not score or rank')
    expect(all).toContain('no score, grade or ranking')
  })
  it('keeps the one-visit caution', () => {
    expect(copy.CAUTION).toContain('one visit on one day')
  })
})
