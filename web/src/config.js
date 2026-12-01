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

// Most result rows drawn at once. Search narrows the list; order never changes.
export const MAX_RESULTS = 60

export const SOURCE_URL =
  'https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/module_facilities.xsp?module=Food'
export const WPR_URL = 'https://wausaupilotandreview.com/'
export const CONTACT_PHONE = '715-301-5539'
export const CONTACT_EMAIL = 'editor@wausaupilotandreview.com'
export const CONTACT_POST = 'PO Box 117, Wausau, WI 54402'
