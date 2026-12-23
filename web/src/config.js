// Reader-facing defaults for the embed. Each one is logged in DECISIONS.md.
// Change the value here and nowhere else.

// Wording for a most-recent Routine inspection with Priority Foundation
// items and no Priority items (status PF_ONLY).
export const PF_ONLY_WORDING = {
  lead: 'No priority violations.',
  one: 'priority foundation item',
  many: 'priority foundation items',
}

// Result rows show the status sentence and its date under the address.
// The mock-up's rows show name and address only; CLAUDE.md asks for all four.
export const SHOW_STATUS_IN_RESULTS = true

// A row of first-letter buttons above the list, for browsing without typing.
// It narrows the A-to-Z list to one letter; it is not a sort.
export const SHOW_LETTER_BAR = true

// A "Town or city" menu beside the search box. It narrows the A-to-Z list to
// one mailing-address community (build/place.py); it is not a sort.
export const SHOW_PLACE_FILTER = true

// Most result rows drawn at once. Search narrows the list; order never changes.
export const MAX_RESULTS = 60

// "Marathon County at a glance": the month's totals and most-cited rules,
// shown where a record will appear, before one is chosen. Names no restaurant.
export const SHOW_GLANCE = true
export const GLANCE_TOP_RULES = 5
export const GLANCE_TREND_MONTHS = 24   // columns in the month-by-month chart

// Replies from restaurants (build/replies.py): shows a reply beside its
// record and invites owners to send one. The invitation is a promise to
// print replies, so the publisher decides this before launch. Set false to
// remove the replies, the invitation and the line in "How this lookup works".
export const SHOW_OWNER_REPLIES = true
// Must match REPLY_MAX_WORDS in build/config.py (a test checks it).
export const REPLY_MAX_WORDS = 200

// WPR's one-line note on what a cited rule covers (web/src/glossary.js),
// shown under the county's own title. Needs an editor's read before launch.
export const SHOW_RULE_EXPLAINERS = true

// A strip of markers, one per inspection, above the history list.
export const SHOW_TIMELINE = true

// Where a story card's "See the full record" link goes. Set this to the
// WordPress page that holds the lookup once there is one; until then the
// card links to the lookup's own address.
export const LOOKUP_PAGE_URL = ''

export const SOURCE_URL =
  'https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/module_facilities.xsp?module=Food'
export const WPR_URL = 'https://wausaupilotandreview.com/'
// The county's page for the public: licensing, and its food illness report form.
export const COUNTY_FOOD_URL = 'https://www.marathoncounty.gov/services/licenses-permits/food-restaurants'
export const CONTACT_PHONE = '715-301-5539'
export const CONTACT_EMAIL = 'editor@wausaupilotandreview.com'
export const CONTACT_POST = 'P.O. Box 117, Wausau, WI 54402'
