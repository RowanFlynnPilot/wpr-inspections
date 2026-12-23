// Writes COPY_REVIEW.md: every sentence the lookup can say, for an editor to read.
//
//   npm --prefix web run copy
//
// Built from the same modules the embed uses, so it cannot drift from the page.
// A test fails if the committed file is out of date.

import { writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import * as copy from '../src/copy.js'
import { PF_ONLY_WORDING } from '../src/config.js'
import { RULES } from '../src/glossary.js'
import { historySummary, statusSentence, streakLabel, violationTags } from '../src/wording.js'

export const OUTPUT = fileURLToPath(new URL('../../COPY_REVIEW.md', import.meta.url))

const base = {
  date: '2026-09-22', priority: 0, priority_foundation: 0, core: 0, priority_corrected: 0,
  foundation_corrected: 0, foundation_correct_by: null, reinspection_required: false,
  has_repeat_priority: false, clean_streak: 0, follow_up: null,
}
const s = (status, extra = {}) => ({ ...base, status, ...extra })
const followUp = (outcome) => ({ date: '2026-10-13', outcome })

const STATUS_CASES = [
  ['No routine inspection yet', null],
  ['No violations', s('CLEAN')],
  ['Core items only', s('CORE_ONLY', { core: 2 })],
  ['Priority foundation, one item, with a correct-by date', s('PF_ONLY', { priority_foundation: 1, foundation_correct_by: '2026-10-06' })],
  ['Priority foundation, one item, corrected on site', s('PF_ONLY', { priority_foundation: 1, foundation_corrected: 1 })],
  ['Priority foundation, several, all corrected on site', s('PF_ONLY', { priority_foundation: 3, foundation_corrected: 3 })],
  ['Priority foundation, several, no shared date', s('PF_ONLY', { priority_foundation: 2 })],
  ['One priority, corrected on site', s('PRIORITY_CORRECTED', { priority: 1, priority_corrected: 1 })],
  ['One priority, repeat, corrected on site', s('PRIORITY_CORRECTED', { priority: 1, priority_corrected: 1, has_repeat_priority: true })],
  ['Several priority, all corrected on site', s('PRIORITY_CORRECTED', { priority: 3, priority_corrected: 3 })],
  ['Several priority, all corrected, at least one repeat', s('PRIORITY_CORRECTED', { priority: 2, priority_corrected: 2, has_repeat_priority: true })],
  ['One priority, re-inspection required, no follow-up yet', s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true })],
  ['One priority, repeat, re-inspection required', s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true, has_repeat_priority: true })],
  ['One priority, not corrected on site, no re-inspection required', s('PRIORITY_FOLLOWUP', { priority: 1 })],
  ['Several priority, some corrected, no re-inspection required', s('PRIORITY_FOLLOWUP', { priority: 3, priority_corrected: 1 })],
  ['Re-inspection required with no priority item', s('PRIORITY_FOLLOWUP', { core: 3, reinspection_required: true })],
  ['One priority; follow-up found nothing', s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true, follow_up: followUp('CLEAR') })],
  ['One priority, repeat; follow-up found nothing', s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true, has_repeat_priority: true, follow_up: followUp('CLEAR') })],
  ['Several priority, a repeat; follow-up found a priority item', s('PRIORITY_FOLLOWUP', { priority: 2, reinspection_required: true, has_repeat_priority: true, follow_up: followUp('PRIORITY_PRESENT') })],
  ['Several priority; follow-up found nothing', s('PRIORITY_FOLLOWUP', { priority: 2, reinspection_required: true, follow_up: followUp('CLEAR') })],
  ['Priority; follow-up found items, none priority', s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true, follow_up: followUp('NO_PRIORITY') })],
  ['Priority; follow-up found a priority item', s('PRIORITY_FOLLOWUP', { priority: 1, reinspection_required: true, follow_up: followUp('PRIORITY_PRESENT') })],
  ['No priority, re-inspection required; follow-up found nothing', s('PRIORITY_FOLLOWUP', { core: 2, reinspection_required: true, follow_up: followUp('CLEAR') })],
]

const v = (category, extra = {}) => ({
  item: '1', code: '1-1', title: 'T', category, repeat: false,
  corrected_during_inspection: false, observation: '', correction: '', correct_by: null, ...extra,
})
const visit = (violations, extra = {}) => ({
  date: '2026-09-22', type: 'Routine', reinspection_required: false,
  violations, corrected_violations: [], ...extra,
})
const fixed = { corrected_during_inspection: true }

const HISTORY_CASES = [
  ['Nothing found', visit([])],
  ['Core only', visit([v('Core'), v('Core')])],
  ['Priority foundation only', visit([v('Priority Foundation')])],
  ['Priority foundation and core', visit([v('Priority Foundation'), v('Core')])],
  ['Priority corrected, with core', visit([v('Priority', fixed), v('Core'), v('Core')])],
  ['Priority repeat corrected, foundation and core', visit([v('Priority', { ...fixed, repeat: true }), v('Priority Foundation'), v('Core')])],
  ['Several priority, some corrected, some repeat', visit([v('Priority', fixed), v('Priority', { repeat: true }), v('Priority')])],
  ['Priority, re-inspection required', visit([v('Priority'), v('Core')], { reinspection_required: true })],
  ['Follow-up: earlier items corrected, nothing new', visit([], { type: 'Follow Up', corrected_violations: [v('Priority'), v('Core')] })],
  ['Follow-up: an item still observed', visit([v('Priority')], { type: 'Follow Up', reinspection_required: true, corrected_violations: [v('Core')] })],
]

export function buildDeck() {
  const out = []
  const add = (...lines) => out.push(...lines)
  const quote = (text) => `> ${text}`

  add('# Copy review: restaurant inspections lookup', '',
    'Every sentence the lookup can say that Wausau Pilot & Review wrote. The county\'s own text (violation titles, observations, corrections) is shown as the county wrote it and is not listed here.', '',
    'Generated from the code by `npm --prefix web run copy`. Do not edit this file: change the source named under each heading, then regenerate.', '')

  add('## 1. Fixed text', '', 'Source: `web/src/copy.js`', '',
    '**Under the headline**', '', quote(copy.DEK), '',
    '**Under the search box**', '', quote(copy.SEARCH_HINT), '',
    '**On a phone, the button that opens the town and letter buttons**', '', quote(copy.BROWSE.label), '',
    '**The town or city buttons**', '', quote(`${copy.PLACE_FILTER.label}: ${copy.PLACE_FILTER.all}`), '', quote(copy.PLACE_FILTER.hint), '',
    "**Above an editor's note on a record**", '', quote(`${copy.NOTE_LABEL} · [date]`), '',
    '**Under every status**', '', quote(copy.CAUTION), '',
    '**Under "Show facilities and maintenance"**', '', quote(copy.CORE_NOTE), '',
    '**Under the inspection history**', '', quote(copy.HISTORY_NOTE), '',
    '**Before a restaurant is chosen**', '', quote(`${copy.EMPTY.title}. ${copy.EMPTY.body}`), '',
    '**When a search finds nothing**', '', quote(`${copy.NO_MATCH.body} ${copy.NO_MATCH.scope}`), '',
    '**When a search finds nothing only because a town or letter is chosen** (example)', '',
    quote(copy.NO_MATCH.narrowed('Athens', '', 1)), '', quote(`Button: ${copy.NO_MATCH.widen}`), '',
    '**Under the date of the most recent routine inspection** (examples)', '',
    quote('Inspected about 2 months ago'), '', quote('Inspected more than a year ago'), '',
    '**When a link points to a record that is not there**', '', quote(`${copy.UNKNOWN_RECORD.title}. ${copy.UNKNOWN_RECORD.body}`), '',
    '**Beside the drawn kitchen** (one line per category, shown when that category is chosen)', '',
    quote(copy.KITCHEN.lit.priority), '', quote(copy.KITCHEN.lit.foundation), '', quote(copy.KITCHEN.lit.core), '',
    quote(copy.KITCHEN.note), '',
    '**Read out in place of the drawing, for a reader who cannot see it**', '', quote(copy.KITCHEN.alt), '',
    '**At the foot of a printed record**', '', quote(`${copy.PRINT_FOOT} [web address]`), '',
    '**On the monthly story graphics**', '',
    quote(`${copy.GRAPHIC.kicker} · [month]`), '', quote(`[share] ${copy.GRAPHIC.claim}`), '',
    quote(`[count] of [count] ${copy.GRAPHIC.claimCount}`), '',
    quote(copy.GRAPHIC.cited), '', quote(copy.GRAPHIC.noneCited), '',
    quote(copy.GRAPHIC.chartTitle), '', quote(copy.GRAPHIC.chartNote), '', quote(copy.GRAPHIC.source), '',
    '**When no record has been added for more than 45 days**', '',
    quote(`${copy.STALE.body('Nov. 30, 2026')} ${copy.STALE.county}.`), '',
    '**While the lookup holds only part of the county\'s list**', '',
    quote(`Under the list: ${copy.COVERAGE.soFar(38, 'May 2023')}`), '',
    quote(`When a search finds nothing: ${copy.COVERAGE.soFar(38, 'May 2023')} ${copy.COVERAGE.missing} ${copy.COVERAGE.county}.`), '',
    quote(copy.COVERAGE.how(38, 'May 2023').join(' ')), '',
    '**For a month with too few inspections for a percentage**', '',
    quote(copy.COVERAGE.smallMonth), '', quote(copy.COVERAGE.smallCited), '', quote(copy.COVERAGE.smallColumns), '',
    '**With a reply from the restaurant** (the reply itself is the restaurant\'s words)', '',
    quote(`${copy.REPLY.label} · received [date]`), '', quote('[name, role], about the [date] inspection'), '',
    quote(copy.REPLY.note), '', quote(`On a story card: ${copy.REPLY.card}`), '',
    quote(`To owners: ${copy.REPLY.invite}`), '', quote(`${copy.REPLY.how[0]} ${copy.REPLY.how[1]}`), '',
    '**On every record**', '', quote(`${copy.OWNER_NOTE.lead} ${copy.OWNER_NOTE.body} [editor's email].`), '',
    '**Footer**', '', quote(copy.FOOTER.labels), '', quote(copy.FOOTER.nonAffiliation), '',
    quote(`${copy.FOOTER.concern} ${copy.FOOTER.concernLink}.`), '')

  add('### How this lookup works', '')
  copy.HOW_IT_WORKS.forEach(([lead, text], n) => {
    add(`- **${lead}** ${text}${n === copy.HOW_IT_WORKS.length - 1 ? " [editor's email]." : ''}`)
  })
  add('')
  for (const group of copy.GUIDE) {
    add(`### ${group.heading}`, '')
    for (const [lead, text] of group.items) add(`- ${lead ? `**${lead}** ` : ''}${text}`)
    add('')
  }

  add('## 2. Status sentences', '',
    'Source: `web/src/wording.js`; the priority foundation words are `PF_ONLY_WORDING` in `web/src/config.js` ',
    `(now: "${PF_ONLY_WORDING.lead}" / "${PF_ONLY_WORDING.one}" / "${PF_ONLY_WORDING.many}").`, '',
    'Example dates: routine inspection Sept. 22, 2026; follow-up Oct. 13, 2026.', '',
    '| When the most recent routine inspection had | The lookup says |', '| --- | --- |')
  for (const [label, status] of STATUS_CASES) add(`| ${label} | ${statusSentence(status)} |`)
  add('', `Streak label, shown at the threshold: "${streakLabel(3)}"`, '')

  add('## 3. History lines', '', 'Source: `web/src/wording.js` `historySummary`', '',
    '| The visit recorded | The history line says |', '| --- | --- |')
  for (const [label, inspection] of HISTORY_CASES) add(`| ${label} | ${historySummary(inspection)} |`)
  add('')

  const tagged = v('Priority', { repeat: true, ...fixed, correct_by: '2026-10-06' })
  const later = visit([], { date: '2026-10-13', type: 'Follow Up', corrected_violations: [tagged] })
  add('## 4. Labels on a cited item', '', 'Source: `web/src/wording.js` `violationTags`. Each restates a label in the county record.', '')
  for (const tag of violationTags(tagged, visit([tagged]), later)) add(`- ${tag}`)
  add('')

  add('## 5. What each rule covers', '',
    'Source: `web/src/glossary.js`. Drafted from the FDA Food Code, which the Wisconsin Food Code adopts. ',
    '**Not yet checked against the Wisconsin text.** Confirm temperatures and times in particular.', '',
    `${Object.keys(RULES).length} sections. Shown under the county's title, labeled "What this rule covers".`, '',
    '| Section | Short name | Note |', '| --- | --- | --- |')
  for (const [section, [name, covers]] of Object.entries(RULES)) add(`| ${section} | ${name} | ${covers} |`)
  add('')
  return out.join('\n')
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  writeFileSync(OUTPUT, buildDeck(), 'utf8')
  console.log(`wrote ${OUTPUT}`)
}
