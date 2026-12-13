// Which picture goes with a food code section.
//
// A picture shows what a rule is ABOUT (hands, temperature, the building).
// It never shows how serious a violation is: every icon is drawn the same
// way and in the same colour, and severity stays the county's category.

import { sectionOf } from './glossary.js'

export const FAMILIES = [
  'hands', 'temperature', 'date', 'separate', 'person', 'label', 'clean',
  'equipment', 'plumbing', 'building', 'pest', 'chemical', 'food', 'rule',
]

// Sections whose subject differs from the rest of their chapter.
const BY_SECTION = {
  '2-301.11': 'hands', '2-301.12': 'hands', '2-301.14': 'hands', '2-301.15': 'hands',
  '3-301.11': 'hands', '5-202.12': 'hands', '5-205.11': 'hands',
  '6-301.11': 'hands', '6-301.12': 'hands', '6-301.14': 'hands',
  '3-401.11': 'temperature', '3-403.11': 'temperature', '3-501.13': 'temperature',
  '3-501.14': 'temperature', '3-501.15': 'temperature', '3-501.16': 'temperature',
  '3-501.19': 'temperature', '4-204.112': 'temperature', '4-302.12': 'temperature',
  '3-501.17': 'date', '3-501.18': 'date',
  '3-302.11': 'separate', '3-304.12': 'separate', '3-304.14': 'separate', '3-305.11': 'separate',
  '3-302.12': 'label', '3-602.11': 'label', '3-603.11': 'label', '7-102.11': 'label',
  '4-301.12': 'clean', '4-302.14': 'clean', '4-501.114': 'clean',
  '6-501.12': 'clean', '6-501.16': 'clean',
  '6-202.15': 'pest', '6-501.111': 'pest',
  '5-501.113': 'building',
}

// Everything else goes by the food code's own chapters and parts.
const BY_PART = { '4-6': 'clean', '4-7': 'clean', '4-9': 'clean' }
const BY_CHAPTER = {
  2: 'person', 3: 'food', 4: 'equipment', 5: 'plumbing', 6: 'building', 7: 'chemical',
}

/** The family for a county code string. 'rule' when the section is not one we know. */
export function familyOf(code) {
  const section = sectionOf(code || '')
  if (!section) return 'rule'
  return BY_SECTION[section]
    || BY_PART[section.slice(0, 3)]
    || BY_CHAPTER[section[0]]
    || 'rule'
}
