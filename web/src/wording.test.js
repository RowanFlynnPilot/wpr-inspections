import { describe, expect, it } from 'vitest'
import { ageOf, apDate, historySummary, isSmallMonth, isStale, monthLine, shareLabel, statusSentence, streakLabel, violationTags } from './wording.js'

const base = {
  date: '2026-09-22', priority: 0, priority_foundation: 0, core: 0, priority_corrected: 0,
  foundation_corrected: 0, foundation_correct_by: null, reinspection_required: false,
  has_repeat_priority: false, clean_streak: 0, follow_up: null,
}
const s = (status, extra = {}) => ({ ...base, status, ...extra })
const v = (category, extra = {}) => ({
  item: '1', code: '1-1', title: 'T', category, repeat: false,
  corrected_during_inspection: false, observation: '', correction: '', correct_by: null, ...extra,
})
const insp = (violations, extra = {}) => ({
  date: '2026-09-22', type: 'Routine', reinspection_required: false,
  violations, corrected_violations: [], ...extra,
})

describe('apDate', () => {
  it('uses AP month style', () => {
    expect(apDate('2026-09-22')).toBe('Sept. 22, 2026')
    expect(apDate('2025-07-09')).toBe('July 9, 2025')
    expect(apDate('2026-03-03')).toBe('March 3, 2026')
  })
  it('drops the year only when it matches the other date', () => {
    expect(apDate('2026-10-27', '2026-10-06')).toBe('Oct. 27')
    expect(apDate('2027-01-05', '2026-12-20')).toBe('Jan. 5, 2027')
  })
})

describe('statusSentence matches the mock-up', () => {
  it('no routine inspection', () => {
    expect(statusSentence(null)).toBe('No routine inspection on record yet.')
  })
  it('clean', () => {
    expect(statusSentence(s('CLEAN'))).toBe('No violations found.')
  })
  it('core only', () => {
    expect(statusSentence(s('CORE_ONLY', { core: 2 }))).toBe('No priority violations.')
  })
  it('priority foundation with a correct-by date', () => {
    expect(statusSentence(s('PF_ONLY', {
      date: '2026-08-18', priority_foundation: 1, foundation_correct_by: '2026-09-01',
    }))).toBe('No priority violations. One priority foundation item, due for correction by Sept. 1.')
  })
  it('priority foundation corrected on site, and plain', () => {
    expect(statusSentence(s('PF_ONLY', { priority_foundation: 2, foundation_corrected: 2 })))
      .toBe('No priority violations. Two priority foundation items, all corrected during the inspection.')
    expect(statusSentence(s('PF_ONLY', { priority_foundation: 3 })))
      .toBe('No priority violations. Three priority foundation items.')
  })
  it('one priority corrected', () => {
    expect(statusSentence(s('PRIORITY_CORRECTED', { priority: 1, priority_corrected: 1 })))
      .toBe('One priority violation, corrected during the inspection.')
  })
  it('one priority, repeat, corrected', () => {
    expect(statusSentence(s('PRIORITY_CORRECTED', {
      priority: 1, priority_corrected: 1, has_repeat_priority: true,
    }))).toBe('One priority violation, which the inspector marked as a repeat. It was corrected during the inspection.')
  })
  it('several priority corrected', () => {
    expect(statusSentence(s('PRIORITY_CORRECTED', { priority: 3, priority_corrected: 3 })))
      .toBe('Three priority violations, all corrected during the inspection.')
  })
  it('follow-up found it corrected', () => {
    expect(statusSentence(s('PRIORITY_FOLLOWUP', {
      date: '2026-10-06', priority: 1, reinspection_required: true,
      follow_up: { date: '2026-10-27', outcome: 'CLEAR' },
    }))).toBe('One priority violation was found Oct. 6. A follow-up inspection Oct. 27 found it corrected.')
  })
  it('follow-up found a priority violation', () => {
    expect(statusSentence(s('PRIORITY_FOLLOWUP', {
      date: '2026-11-03', priority: 2, reinspection_required: true,
      follow_up: { date: '2026-11-17', outcome: 'PRIORITY_PRESENT' },
    }))).toBe('Two priority violations were found Nov. 3. A follow-up inspection Nov. 17 found a priority violation.')
  })
  it('keeps the repeat label when a follow-up exists', () => {
    const followed = { date: '2026-10-06', reinspection_required: true, has_repeat_priority: true,
      follow_up: { date: '2026-10-27', outcome: 'CLEAR' } }
    expect(statusSentence(s('PRIORITY_FOLLOWUP', { ...followed, priority: 1 })))
      .toBe('One priority violation, which the inspector marked as a repeat, was found Oct. 6. A follow-up inspection Oct. 27 found it corrected.')
    expect(statusSentence(s('PRIORITY_FOLLOWUP', { ...followed, priority: 2 })))
      .toBe('Two priority violations were found Oct. 6. The inspector marked at least one as a repeat. A follow-up inspection Oct. 27 found them corrected.')
  })
  it('follow-up required, none on record yet', () => {
    expect(statusSentence(s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true })))
      .toBe('One priority violation. The county required a follow-up inspection.')
  })
  it('not corrected on site, no follow-up required', () => {
    expect(statusSentence(s('PRIORITY_FOLLOWUP', { priority: 1 })))
      .toBe('One priority violation. It was not marked corrected during the inspection.')
    expect(statusSentence(s('PRIORITY_FOLLOWUP', { priority: 2, priority_corrected: 1 })))
      .toBe('Two priority violations. Not all were marked corrected during the inspection.')
  })
  it('re-inspection required with no priority item', () => {
    expect(statusSentence(s('PRIORITY_FOLLOWUP', { core: 4, reinspection_required: true })))
      .toBe('No priority violations. The county required a follow-up inspection.')
  })
  it('refuses an unknown status', () => {
    expect(() => statusSentence(s('GRADE_A'))).toThrow('Unknown status')
  })
  it('never words a score, grade or rank', () => {
    const all = ['CLEAN', 'CORE_ONLY', 'PF_ONLY', 'PRIORITY_CORRECTED', 'PRIORITY_FOLLOWUP']
      .map((e) => statusSentence(s(e, { priority: 1, priority_foundation: 1 }))).join(' ')
    expect(all).not.toMatch(/score|grade|rank|worst|best|fail|pass/i)
  })
})

describe('historySummary matches the mock-up', () => {
  it('nothing found', () => expect(historySummary(insp([]))).toBe('No violations found'))
  it('core only', () => {
    expect(historySummary(insp([v('Core')]))).toBe('No priority violations; 1 core item')
  })
  it('priority foundation only', () => {
    expect(historySummary(insp([v('Priority Foundation')])))
      .toBe('No priority violations; 1 priority foundation item')
  })
  it('priority corrected with core', () => {
    expect(historySummary(insp([
      v('Priority', { corrected_during_inspection: true }), v('Core'), v('Core'),
    ]))).toBe('1 priority (corrected during inspection), 2 core items')
  })
  it('priority repeat, foundation and core', () => {
    expect(historySummary(insp([
      v('Priority', { repeat: true, corrected_during_inspection: true }),
      v('Priority Foundation'), v('Core'),
    ]))).toBe('1 priority (repeat, corrected during inspection), 1 priority foundation, 1 core item')
  })
  it('follow-up required', () => {
    expect(historySummary(insp([v('Priority'), v('Core')], { reinspection_required: true })))
      .toBe('1 priority (follow-up required), 1 core item')
  })
  it('follow-up with everything corrected', () => {
    expect(historySummary(insp([], { type: 'Follow Up', corrected_violations: [v('Priority')] })))
      .toBe('Earlier violation corrected; nothing new found')
  })
  it('follow-up with an item still observed', () => {
    expect(historySummary(insp([v('Priority')], {
      type: 'Follow Up', reinspection_required: true, corrected_violations: [v('Core')],
    }))).toBe('1 priority (follow-up required); 1 earlier item corrected')
  })
})

describe('labels', () => {
  it('streak', () => {
    expect(streakLabel(3)).toBe('Three routine inspections in a row with no priority violations')
  })
  it('tags restate county labels only', () => {
    const item = v('Priority', { item: '16', code: '4-501.114 (A)', repeat: true, correct_by: '2026-10-20' })
    const routine = insp([item], { date: '2026-10-06' })
    const followUp = insp([], { date: '2026-10-27', type: 'Follow Up', corrected_violations: [item] })
    expect(violationTags(item, routine, followUp)).toEqual([
      'Marked repeat by inspector', 'Correct by Oct. 20, 2026', 'Found corrected at follow-up, Oct. 27'])
    expect(violationTags(v('Core'), routine, null)).toEqual([])
  })
})

describe('ageOf', () => {
  const today = new Date(2026, 11, 14)
  it.each([
    ['2026-12-14', 'today'],
    ['2026-12-13', 'yesterday'],
    ['2026-12-04', '10 days ago'],
    ['2026-11-09', 'about five weeks ago'],
    ['2026-10-06', 'about two months ago'],
    ['2026-03-10', 'about nine months ago'],
    ['2025-12-14', 'a year ago'],
    ['2025-06-01', 'more than a year ago'],
    ['2024-06-01', 'more than two years ago'],
    ['2027-01-01', ''],
  ])('%s -> %s', (iso, words) => {
    expect(ageOf(iso, today)).toBe(words)
  })
})

describe('a month too small for a percentage', () => {
  it('is small only when it has inspections, and fewer than the minimum', () => {
    expect(isSmallMonth(5, 10)).toBe(true)
    expect(isSmallMonth(10, 10)).toBe(false)
    expect(isSmallMonth(0, 10)).toBe(false)
    expect(isSmallMonth(5, 0)).toBe(false)
    expect(isSmallMonth(5, undefined)).toBe(false)
  })
  it('is said as a count, and an ordinary month as a percentage', () => {
    expect(shareLabel(0.4, 5, 10)).toBe('2 of 5')
    expect(shareLabel(0.72, 25, 10)).toBe('72%')
    expect(shareLabel(0.4, 5, 0)).toBe('40%')
  })
})

describe('isStale', () => {
  const today = new Date(2027, 0, 20)
  it('is true only past the allowed days since a record was last added', () => {
    expect(isStale({ last_added: '2026-11-30', stale_after_days: 45 }, today)).toBe(true)    // 51 days
    expect(isStale({ last_added: '2026-12-06', stale_after_days: 45 }, today)).toBe(false)   // exactly 45
    expect(isStale({ last_added: '2026-12-05', stale_after_days: 45 }, today)).toBe(true)
  })
  it('is never true when the build turns it off or has no date', () => {
    expect(isStale({ last_added: '2020-01-01', stale_after_days: 0 }, today)).toBe(false)
    expect(isStale({ last_added: null, stale_after_days: 45 }, today)).toBe(false)
    expect(isStale({ last_added: '2020-01-01' }, today)).toBe(false)
    expect(isStale(null, today)).toBe(false)
  })
})

describe('monthLine', () => {
  it('lists the kinds of visit, and says a single kind once', () => {
    expect(monthLine(17, { 'Follow Up': 1, 'Pre-inspection': 1, Routine: 15 }))
      .toBe('That month had 17 inspections: one follow-up, one pre-inspection and 15 routine.')
    expect(monthLine(2, { Routine: 2 })).toBe('That month had two routine inspections.')
    expect(monthLine(1, { 'Follow Up': 1 })).toBe('That month had one follow-up inspection.')
    expect(monthLine(1, { 'Pre-inspection': 1 })).toBe('That month had one pre-inspection.')
  })
})
