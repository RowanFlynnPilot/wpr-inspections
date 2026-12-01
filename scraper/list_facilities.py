"""Walk the whole facility list and return the facility index.

The list is one XPages view, 50 rows a page. `Next` is a JavaScript postback
with no href, so it has to be clicked. Each row's link to its facility page
is in an inline script, which parse_facility_list reads.

NOT YET RUN END TO END: page 1 is covered by a fixture. Clicking through the
later pages was stopped by the portal's bot check on 2026-11-30 (see
DECISIONS.md, "Portal access"). Confirm the page-change wait below on the
first permitted run.
"""

from scraper.client import raise_if_blocked
from scraper.config import LIST_URL
from scraper.parse import ParseError, parse_facility_list

NEXT_LINK = 'a[id$="__Next__lnk"]'
MAX_PAGES = 40  # the list was 12 pages on 2026-11-30; a runaway loop raises


def list_facilities(portal):
    """Return every list row, in list order. Raises on any duplicate."""
    page = portal.page
    parsed = parse_facility_list(portal.get(LIST_URL))
    rows = list(parsed["rows"])

    pages = 1
    while parsed["has_next"]:
        pages += 1
        if pages > MAX_PAGES:
            raise ParseError(f"facility list ran past {MAX_PAGES} pages")
        previous_first = parsed["rows"][0]["source_id"]
        portal.pause()
        page.locator(NEXT_LINK).first.click()
        page.wait_for_load_state("networkidle")
        raise_if_blocked(200, page.title(), LIST_URL)
        parsed = parse_facility_list(page.content())
        if parsed["rows"][0]["source_id"] == previous_first:
            raise ParseError(f"facility list did not advance to page {pages}")
        rows.extend(parsed["rows"])

    seen = set()
    for row in rows:
        if row["source_id"] in seen:
            raise ParseError(f"facility listed twice: {row['name']} ({row['source_id']})")
        seen.add(row["source_id"])
    return rows
