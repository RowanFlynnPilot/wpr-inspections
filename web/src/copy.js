import { REPLY_MAX_WORDS } from './config.js'
import { countWord } from './wording.js'

// Every fixed sentence Wausau Pilot & Review says on the lookup, in one place.
//
// Sentences that change with a record (status, history lines, tags) are
// built in wording.js. Notes on food code sections are in glossary.js.
// `npm run copy` writes all three out as COPY_REVIEW.md for an editor.

export const DEK = "Look up a Marathon County restaurant to see what health inspectors found on their most recent visit, in the county's own terms."

export const SEARCH_HINT = 'A street or town works too.'

export const PLACE_FILTER = {
  label: 'Town or city',
  all: 'All of Marathon County',
  hint: 'Taken from the mailing address, which can differ from the municipality.',
}
// Heads each editor's note on a record (editorial/notes.json), followed by its date.
export const NOTE_LABEL = 'Note from Wausau Pilot & Review'
export const CAUTION = 'An inspection records one visit on one day. Conditions can be better or worse on any other day.'

export const CORE_NOTE = 'Upkeep, cleaning and building items. The food code does not treat these as direct food safety hazards.'

export const HISTORY_NOTE = 'History covers this license only. A restaurant that changed owners or licenses starts a new record.'

// Opens the town and first-letter buttons under the search box.
export const BROWSE = { label: 'Browse by town or first letter' }

export const EMPTY = {
  title: 'Choose a restaurant',
  body: 'Search by name, then select a restaurant to see its most recent inspection and its history.',
}

// While the archive holds only part of the county's list (meta.complete is false).
export const COVERAGE = {
  soFar: (count, since) => `This lookup holds ${count === 1 ? 'one restaurant' : `${countWord(count)} restaurants`} so far${since ? `, with inspections back to ${since}` : ''}. It does not yet list every restaurant in Marathon County, and more are added each month.`,
  missing: 'A restaurant that is not here has not been added yet. That says nothing about its inspections.',
  county: "The county's own site lists every licensed restaurant",
  how: (count, since) => ['What is here so far.', `The lookup holds ${count === 1 ? 'one restaurant' : `${countWord(count)} restaurants`}${since ? `, with inspections back to ${since}` : ''}. It is being filled in month by month and does not yet list every restaurant in the county. A restaurant that is missing has not been added yet; that says nothing about its inspections.`],
  smallMonth: 'Too few inspections are on record for this month for a percentage to be fair, so this is a count.',
  smallCited: 'Too few inspections are on record for this month to say which rules were cited most often.',
  smallColumns: 'An outlined column is a month with too few inspections for a percentage to be fair.',
}

// Near the top when no record has been added for longer than the build allows.
export const STALE = {
  body: (date) => `The newest record in this lookup was added ${date}. Inspections since then are not here yet.`,
  county: "The county's site has the latest reports",
}

// Shown when a search finds nothing. The second line says what the lookup leaves out.
export const NO_MATCH = {
  body: 'No restaurant matches that search. Check the spelling, or try one word of the name.',
  scope: 'Food trucks, festival stands and other mobile or temporary vendors are not in this lookup.',
  // The search found nothing only because a town or a letter is also chosen.
  narrowed: (place, letter, n) => {
    const where = [place && `in ${place}`, letter && `under ${letter === '#' ? 'numbers' : letter}`].filter(Boolean).join(' ')
    return `No restaurant matches that search ${where}. ${n === 1 ? 'One restaurant matches' : `${n} restaurants match`} when all of Marathon County is searched.`
  },
  widen: 'Search all of Marathon County',
}

export const UNKNOWN_RECORD = {
  title: 'That record is not in the lookup',
  body: 'The link may be out of date, or the license may have changed. Search by name to find the current record.',
}

// [lead, sentence]. The last item is followed by the editor's email address.
export const HOW_IT_WORKS = [
  ['Where it comes from.', "Every record is an inspection report the Marathon County Health Department posted on its public portal. Each visit in a restaurant's history links to the county's own report."],
  ['What is included.', 'Restaurants and bars the county licenses to serve meals at a fixed location. Food trucks, festival stands and other mobile or temporary vendors are not included.'],
  ['Whose words these are.', "The category of each item, and the “repeat” and “corrected during inspection” labels, are the inspector's. Wausau Pilot & Review does not add to, soften or reclassify them. Short notes on what a rule covers are ours and are marked as such."],
  ['What an inspection covers.', 'How food is handled, stored and kept at temperature, how clean the kitchen is, and the condition of the building and equipment, on the day of the visit. It does not rate the food, the service or the prices.'],
  ['What it does not do.', 'There is no score, grade or ranking, and no way to sort restaurants by violations. The list is alphabetical. A single score hides what the inspector found, and a 2012 Yale Law Journal study of more than 700,000 inspections in 10 jurisdictions found that a good score did not meaningfully predict cleanliness later.'],
  ['What the status means.', "It describes the most recent routine inspection and always shows that inspection's date. A follow-up visit is shown beside it with its own date."],
  ['One license, one record.', 'History never carries over from a previous owner or license, even at the same address.'],
  ['If something looks wrong.', "Compare it with the county's report, linked from each visit. If ours differs, tell us at"],
]

export const GUIDE = [
  {
    heading: "The county's three categories of violation",
    items: [
      ['Priority.', 'A practice that directly prevents foodborne illness, such as cooking and holding temperatures or handwashing.'],
      ['Priority foundation.', 'Something that supports a priority practice, such as soap at the handwashing sink, a sanitizer test kit or trained staff.'],
      ['Core.', 'General sanitation, upkeep and the condition of the building and equipment.'],
    ],
  },
  {
    heading: 'Kinds of visit',
    items: [
      ['Routine.', "The county's regular inspection of the whole operation. The status shown for a restaurant comes from its most recent one."],
      ['Follow-up.', 'A return visit to check on items from an earlier inspection.'],
      ['Pre-inspection.', 'An inspection before a license is issued, such as for a new restaurant or a new owner.'],
    ],
  },
  {
    heading: 'Complexity',
    items: [
      ['', 'Simple, moderate or complex describes how much food preparation a kitchen does. It is part of the license, not a judgment of how the restaurant did.'],
    ],
  },
]

// The drawn kitchen beside the three categories. `lit` says which parts of the
// drawing light up for each category; `alt` describes the drawing for a
// reader who cannot see it.
export const KITCHEN = {
  alt: 'Drawing of a restaurant kitchen: a cooler, a range with a pan on it, a handwashing sink with soap and paper towels, two thermometers, a tiled wall and floor, and a ceiling light.',
  lit: {
    priority: 'In the drawing: cooking on the range, keeping food cold in the cooler and washing hands at the sink.',
    foundation: 'In the drawing: the soap and paper towels at the handwashing sink, and the thermometers.',
    core: 'In the drawing: the floor with its cracked tile, the wall tile and the ceiling light.',
  },
  note: 'The drawing shows the kind of thing each category covers. It is not a picture of any restaurant.',
}

// Followed by the editor's email address.
// A reply from the restaurant, shown beside its record.
export const REPLY = {
  label: 'Reply from the restaurant',
  note: "Lightly edited for brevity and clarity. Wausau Pilot & Review confirmed who sent it and has not checked what it says. It does not change the county's record.",
  card: 'The restaurant has sent a reply. It is shown with the full record.',
  invite: `You can also send a reply of up to ${REPLY_MAX_WORDS} words about an inspection, to be shown with your record.`,
  how: ['Replies from restaurants.', `An owner or manager can send a reply of up to ${REPLY_MAX_WORDS} words about a specific inspection. We confirm who sent it and print it beside the record, marked as the restaurant's words. We do not print criticism of the inspector, or anything abusive or promotional, and we may edit a reply lightly for brevity and clarity. A reply stays with its inspection for as long as that inspection is shown. It does not change the county's record, and there is no charge.`],
}

export const OWNER_NOTE = {
  lead: 'Own or manage this restaurant?',
  body: "This page repeats what the county's reports say. If it does not match your report, or you have a question about your record, write to",
}

// The small search box for a sidebar or the foot of a story.
export const SEARCH_UNIT = {
  label: 'What did inspectors find at a Marathon County restaurant?',
  note: "County inspection reports, in the county's own terms. No scores, no rankings.",
}

// The pictures made for the monthly story (social card and chart).
export const GRAPHIC = {
  kicker: 'Marathon County restaurant inspections',
  claim: 'of inspections recorded no priority violation',
  claimCount: 'inspections recorded no priority violation',
  cited: 'Rules inspectors cited most often',
  noneCited: 'No priority violations were recorded this month.',
  chartTitle: 'Share of inspections with no priority violation, by month',
  chartNote: 'Months with few inspections swing more. Months with none are left out.',
  source: 'Source: Marathon County Health Department inspection reports',
  demo: 'Demonstration data. Every figure here is invented.',
}

// At the foot of a printed record, followed by the record's web address.
export const PRINT_FOOT = "Printed from the Wausau Pilot & Review restaurant inspections lookup. Every item and label is from the Marathon County Health Department's inspection reports. An inspection records one visit on one day. This record online:"

export const FOOTER = {
  labels: "Categories and the “repeat” and “corrected” labels are the inspector's. Wausau Pilot & Review does not score or rank restaurants.",
  nonAffiliation: 'Not affiliated with or endorsed by the Marathon County Health Department.',
  // Checked on the county's site 2026-12-22: the page has its illness report form.
  concern: 'To report a concern about a restaurant, or an illness after eating at one, contact the Marathon County Health Department at 715-261-1900 or through its',
  concernLink: 'Food & Restaurants page',
}
