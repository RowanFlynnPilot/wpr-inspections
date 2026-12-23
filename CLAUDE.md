# wpr-inspections

Restaurant inspection lookup and monthly story data for Wausau Pilot & Review.
Working repo name; rename freely before first push.

Concept doc (the why, written for Shereen):
https://claude.ai/artifact/LwE1jejQUH2jbg62xCWYQM

Lookup mock-up (invented data; the reference for the embed's layout and
wording): https://claude.ai/artifact/V3HFwP3G7QHXRSnQFg6KB8

## What this is

A scraper archives every food inspection the Marathon County Health Department
posts on its HealthSpace portal. From that archive the repo builds:

1. a searchable lookup embed (Preact/Vite, WordPress iframe), and
2. a monthly summary JSON that the monthly story is written from.

WPR stopped running inspections in June 2025 because a flat list of violations
treated a cracked tile like skipped handwashing. Every design rule below exists
to avoid repeating that.

## Non-negotiable editorial rules

These are product requirements, not style preferences. Do not relax them.

- Severity, repeat and corrected-on-site labels come from the county record
  verbatim. Never infer or reclassify them.
- No WPR-computed score, grade, rank or "worst" list. Anywhere.
- A violation count is never the lead element of a record or a headline.
- The lookup is search only, alphabetical by default. No sort by violations.
- Every status shows its inspection date.
- A new Facility ID is a new record. Never merge history across Facility IDs,
  even at the same address.
- The archive is append-only. An inspection, once stored, is never deleted or
  rewritten. If the county's copy changes, fail (see Archive).

## Source

Base: `https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/`

Use the `www` host. The bare `healthspace.com` host (which the county's own
site links to) fails TLS validation. Do not disable certificate checks.

The site is IBM Domino XPages. Navigation is JavaScript postbacks: table rows
and pager links have no usable hrefs. Use Playwright and click.

Verified by hand on 2026-11-30 (full list pass, seven facilities, four
reports):

**Facility list** `module_facilities.xsp?module=Food`
- `table.table tbody tr`, 50 rows per page, rows are click targets.
- Pager: `Next` / `Previous` anchors whose ids contain `pager`. A-Z letter
  filter above the table.
- Row text: name; address; `Last inspection: Mon D, YYYY` (can be blank);
  `Type: Retail Food - Serving Meals` with optional suffix `, Transient`,
  `, Mobile`, `, Mobile Base`; also `DPI School`.
- Size on 2026-11-30: 563 facilities over 12 pages. 391 plain Serving Meals,
  135 Transient, 26 Mobile, 7 Mobile Base, 4 DPI School. 57 had no
  last-inspection date.

**Facility page** `formFacility.xsp`
- Fields: Facility name, Location, Facility ID (e.g. `RMEH-CPKR6H`),
  Last inspection, Type, Status (e.g. `Permitted`), Phone number.
- Inspection history: one entry per inspection, `D-Mon-YYYY - <type>`, then a
  summary line such as `1 priority, 1 priority foundation, 2 core, 1 repeat`
  or `No items found`. Entries are click targets.
- Inspection types seen: `Routine`, `Pre-inspection`, `Follow Up`.
- No sampled facility shows an inspection before May 2023.
- Two sampled facilities' histories begin with a `Pre-inspection`. One of
  them is known to have operated earlier under a different Facility ID.

**Inspection report** `formInspection.xsp`
- Tabs Main / Violations / Temperatures / Images. All tab content is in the
  DOM on load; no tab clicks needed to read it.
- Main: Facility name, Inspection date, Facility type, Year round facility,
  Complexity rating (`Moderate`, `Complex` seen), Inspection type,
  Re-inspection required (`Yes`/`No`), License status.
- Each violation:
  - header `<item no> - <food code section> - <TITLE>`
    e.g. `22 - 3-501.16 (A) (2) AND (B) - TCS FOOD - COLD HOLDING`
  - category: `Priority` | `Priority Foundation` | `Core`
  - `Observation:` text. The label carries optional tags in parentheses:
    `Observation (REPEAT) (CORRECTED DURING INSPECTION): ...`
  - `Correction:` text, optionally ending `Correct By: DD-Mon-YYYY`.
- A `Follow Up` report has two sections: `Observed violations` (new or
  still-present items) and `Corrected violations` (items from the earlier
  visit, repeated in full, now corrected). The one sampled had 0 observed and
  15 corrected against a 16-item routine inspection a month earlier. There is
  no explicit link to the earlier report; match on facility and item/code.

**Not verified yet. Confirm before relying on it:**
- A `Follow Up` where a problem persisted. Presumably it appears under
  `Observed violations`; fixture one before coding status for follow-ups.
- The county's history cutoff rule.
- Whether a new license always creates a new Facility ID.
- No terms of use or robots.txt are posted. Shereen decided on 2026-12-01 not
  to contact the Health Department: she requests the records from the county
  each month, and that file is the expected source (see DECISIONS.md). The
  portal blocks the scraper. Do not run a full backfill.
- The county's monthly file (seen 2026-12-05) lists only name, address,
  visit type and date. It has no violations and no Facility ID, so it cannot
  feed the archive on its own. See DECISIONS.md.

The separate "Retail Food Establishments Not Serving Meals" module (grocery,
convenience) is out of scope.

## Stack

Python + Playwright scraper -> JSON in this repo -> GitHub Actions ->
Preact/Vite -> GitHub Pages -> WordPress iframe embed. No database.

The embed is JSX on Preact (swapped from React on 2026-12-01 for script size).
Hooks come from `preact/hooks`; text inputs use `onInput`. Do not add React.

Dev environment: Windows, PowerShell 5.1. Use `python -m pip`. Chain commands
with `;`, not `&&`.

## Layout

```
scraper/
  list_facilities.py   # walk the list -> facility index
  fetch_facility.py    # one facility page -> facility + history entries
  fetch_inspection.py  # one report -> inspection record
  parse.py             # pure HTML -> dict functions, no network
  run.py               # orchestrates a run
  import_saved.py      # archive pages a person saved by hand (the working path)
  county_list.py       # county's monthly .xlsx -> checklist of pages to save
archive/
  facilities/<facility_id>.json   # append-only, source of truth
build/
  status.py            # inspection -> status enum (pure)
  build_public.py      # archive -> web/public/data/*.json
  build_month.py       # archive -> monthly summary JSON
  check.py, digest.py, story_notes.py, story_graphics.py   # newsroom outputs
  notes.py, replies.py # editor's notes and restaurant replies (checked, pure)
  add.py               # add a note or reply without editing JSON
editorial/
  notes.json, replies.json
docs/
  monthly-runbook.md   # the month, step by step
web/                   # Preact/Vite embed
tests/
  fixtures/            # saved HTML from the portal
.github/workflows/scrape.yml
```

Each function does one thing. Parsing is separated from fetching so parsers
are tested against fixtures with no network.

## Archive

One file per Facility ID:

```json
{
  "facility_id": "XXXX-XXXXXX",
  "name": "", "address": "", "type": "", "status": "", "phone": "",
  "first_seen": "YYYY-MM-DD", "last_seen": "YYYY-MM-DD",
  "inspections": [
    {
      "date": "YYYY-MM-DD",
      "type": "Routine",
      "complexity": "Moderate",
      "reinspection_required": false,
      "corrected_violations": [],
      "violations": [
        {
          "item": "22",
          "code": "3-501.16 (A) (2) AND (B)",
          "title": "TCS FOOD - COLD HOLDING",
          "category": "Priority",
          "repeat": true,
          "corrected_during_inspection": true,
          "observation": "",
          "correction": "",
          "correct_by": null
        }
      ]
    }
  ]
}
```

- Inspection key: `(facility_id, date, type)`.
- A run only adds inspections whose key is absent.
- If a stored inspection's key reappears with different content, raise. Do not
  overwrite and do not keep both. A human decides.
- Facility-level fields (name, status, phone) update in place; `last_seen` is
  the last run that found the facility on the list.
- Temperatures and images are not stored.

## Run logic

1. Walk the full facility list. Build `{facility_id, last_inspection}`.
   Facility ID is only on the facility page, so the index is keyed on what the
   list provides and resolved on fetch. Work this out against the live site.
2. For each facility that is new or whose last-inspection date differs from
   the archive, open its page and fetch every history entry not yet archived.
3. Write archive files. Run `build_public.py` and, on the first run of a
   month, `build_month.py` for the previous month.
4. Commit and deploy.

Schedule: weekly. Inspections post all month and county records can reset, so
archiving more often than the story cadence is the point.

Be a polite client: one browser context, sequential requests, a pause between
page loads, and a User-Agent naming Wausau Pilot & Review with
editor@wausaupilotandreview.com.

## Failure policy

One correct path. No fallbacks, no partial publishes.

- A selector that matches nothing raises.
- A category outside the three known values raises.
- An observation tag outside `REPEAT` / `CORRECTED DURING INSPECTION` raises.
- A history summary that disagrees with the parsed violation counts raises.
- An unknown inspection type raises until it is added to the known list on
  purpose.
- Any raise fails the workflow before commit. The live embed keeps the last
  good data.

## Status logic (`build/status.py`)

Pure function of a facility's most recent `Routine` inspection. Returns one
enum value; the web app owns the wording.

| Enum | Condition |
| --- | --- |
| `CLEAN` | no violations |
| `CORE_ONLY` | only Core |
| `PF_ONLY` | Priority Foundation present, no Priority |
| `PRIORITY_CORRECTED` | every Priority item tagged corrected during inspection, no reinspection required |
| `PRIORITY_FOLLOWUP` | any Priority item not corrected on site, or reinspection required |

Separate boolean `has_repeat_priority`: any Priority item tagged REPEAT.

Separate integer `clean_streak`: consecutive most-recent Routine inspections
with no Priority item, counted only within this Facility ID's archive.

Editorial decisions, settled by Shereen on 2026-12-23 (details and her words
in DECISIONS.md). Change one only on her say:
- `PF_ONLY` wording: "No priority violations. One priority foundation item,
  corrected during the inspection."
- Streak length that earns a mention: three.
- Public lookup: restaurants and bars only ("Retail Food - Serving Meals").
  Schools stay out for now. Archive everything; filter in `build_public.py`
  from one explicit allow-list.
- `Follow Up`: status stays the most recent Routine's; the follow-up is added
  beside it with its own date and never erases the routine finding.
  `corrected_violations` uses the same item shape as `violations`.
- Small month floor 10, quiet notice after 45 days, partial-launch wording.

Still open (do not guess; ask Rowan):
- How the county's page lists a problem that persisted at a `Follow Up`. No
  real report has been seen.

## Public data

`build_public.py` writes:
- `index.json`: one row per in-scope facility: id, name, address, status
  enum, status date, clean_streak.
- `facility/<facility_id>.json`: full history for the detail view.

## Monthly summary (`build_month.py`)

`month/<YYYY-MM>.json`:
- inspections count; share with no Priority item
- most-cited Priority code sections with counts (no facility names)
- `persistent`: facilities with `has_repeat_priority` or a Priority item at a
  follow-up inspection that month
- `streaks`: facilities that reached the streak threshold that month

Nothing else is named in the summary.

## Web embed

- Search box first. Results alphabetical.
- Result row: name, address, status sentence, date.
- Detail view: status sentence; Priority and Priority Foundation items with
  observation and correction text and their tags; Core items collapsed under
  "Facilities and maintenance"; complexity rating; prior inspections by date.
- One-line plain-language definition for each category.
- Footer: source link to the county portal, last updated date, and how an
  owner contacts WPR (editor@wausaupilotandreview.com, P.O. Box 117, Wausau, WI
  54402).

WPR design system: teal `#3A867C`, cream `#F6F2E9`, Fraunces display, Public
Sans body, JetBrains Mono for data.

## Where things stand (2026-12-23)

Read this before the build order below; the order is history now.

- Everything in the build order is built and tested except a real backfill.
  The archive is empty and the public page shows invented demo data
  (`tests/fixtures/demo_archive`).
- **How real records get in:** a person saves pages from the portal and runs
  `python -m scraper.import_saved`. The county's monthly file becomes the
  checklist (`scraper.county_list`). Steps: `docs/monthly-runbook.md`. The
  scraper stays blocked and on hold. Never solve, bypass or reuse a session
  past the portal's human check.
- **Next proof needed:** a five-restaurant hand-saved trial, including a
  `Follow Up` where a problem persisted. Follow-up status logic waits on it.
- **Replies from restaurants** are approved (Shereen, 2026-12-15): 200 words,
  no criticism of the inspector, nothing abusive or promotional, "lightly
  edited for brevity and clarity", kept as long as the inspection is shown,
  sender confirmed by email or phone. A reply never changes a status, the
  list or the monthly summary. Add with `python -m build.add reply`.
- **Thin launch:** `LOOKUP_COMPLETE`, `SMALL_MONTH` and `STALE_AFTER_DAYS` in
  `build/config.py` control what the page says while the archive is partial,
  a month is small, or nothing has been added lately. The demo build turns
  the last two off.
- **Embed on WordPress:** a record's address on the host page is
  `<page>#record=<Facility ID>`. `LOOKUP_PAGE_URL` is still unset.
- Every sentence the lookup can say is in `web/src/copy.js` and listed in
  `COPY_REVIEW.md` (`npm --prefix web run copy`; a test fails if it is stale).
- Shereen approved the seven editorial defaults on 2026-12-23 with no
  changes and asked to be sent the sentence sheet (`COPY_REVIEW.md`) to read.
- Every default and who decided it: `DECISIONS.md`. Log new ones there.

## Build order

1. `parse.py` against saved fixtures for the three page types. Tests first.
2. `list_facilities.py`: page through the whole list; report the total.
3. `fetch_facility.py` + `fetch_inspection.py` on five facilities.
4. Find and fixture a `Follow Up` where a violation persisted; resolve that
   open question.
5. Archive writer with the append-only checks.
6. Backfill (only after the Health Department question is settled).
7. `status.py`, `build_public.py`, embed.
8. `build_month.py`.
9. Workflow.

Stop after each step and show results before starting the next.
