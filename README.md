# wpr-inspections

Restaurant inspection lookup and monthly story data for
[Wausau Pilot & Review](https://wausaupilotandreview.com).

The project archives food inspection reports posted by the Marathon County
Health Department and presents them using the county's own severity, repeat
and corrected-on-site labels. It does not score, grade or rank restaurants.

- `CLAUDE.md`: source notes, data model, editorial rules.
- `DECISIONS.md`: every default chosen during the build and how to change it.
- `COPY_REVIEW.md`: every sentence the lookup can say, for an editor to read.
  Generated; regenerate with `npm --prefix web run copy`.
- `docs/health-department-brief.md`: a draft for the access conversation.

## Status (2026-12-23)

The code is complete and tested. It has **not** run on real data: the
archive in this repository is empty and the public page shows invented data.

Live demo, invented data only: https://rowanflynnpilot.github.io/wpr-inspections/

| Part | State |
| --- | --- |
| Parsers | Tested against three real pages: list page 1, one facility, one routine report. |
| Follow Up reports, list pages 2 to 12 | Written to the structure in `CLAUDE.md`. Not yet checked against a real page. |
| Scraper | Stops at the first request: the county portal refuses automated clients. On hold; see `DECISIONS.md`, "Portal access". |
| County's monthly file | It lists visits only, with no findings. `scraper/county_list.py` turns it into a checklist of pages to save. Tested on files the tests build, not on the county's own. |
| Import of hand-saved pages | The way real records get in. Tested on the real fixtures and walked through once with them ([docs/monthly-runbook.md](docs/monthly-runbook.md)). Not yet run on a real month. |
| Archive writer, status, public data, monthly summary, story notes, story graphics | Tested. Build tests use invented data in `tests/fixtures/demo_archive/`. |
| Editorial defaults | Shereen approved all seven on 2026-12-23 with no changes: priority foundation wording, streak of three, restaurants and bars only, follow-ups shown beside the routine status, small-month floor of 10, quiet notice at 45 days, partial-launch wording. `COPY_REVIEW.md` is with her for an editor's read. |
| Replies from restaurants, editor's notes | Approved by Shereen on 2026-12-15. Added with `python -m build.add`. No real reply exists yet. |
| Embed | Tested in a real browser at desktop and phone width and inside a page that stands in for an article, on the invented data. Not yet placed on the WordPress site. |
| Workflows | `ci.yml` tests every push. `scrape.yml` is manual only and has run in demo mode. |
| GitHub Pages | Live, serving the demo build. |

## How it fits together

```
county portal -> scraper/ -> archive/facilities/<facility_id>.json   (committed, append-only)
                                  |
                                  +-> build/build_public.py -> web/public/data/index.json
                                  |                            web/public/data/facility/<id>.json
                                  |                            web/public/data/meta.json
                                  +-> build/build_month.py  -> web/public/data/month/<YYYY-MM>.json
                                                                     |
                                                web/ (Preact/Vite) --+-> GitHub Pages -> WordPress iframe
```

```
scraper/
  config.py            settings: URLs, User-Agent, pause, backfill hold, known values
  client.py            one polite browser session; raises if the portal refuses
  parse.py             pure HTML -> dict parsers and the cross-checks
  list_facilities.py   walk the facility list
  fetch_facility.py    one facility page
  fetch_inspection.py  one report, checked against its history line
  archive.py           append-only archive reader and writer
  run.py               orchestrates a run
  import_saved.py      archive pages a person saved from their own browser
  county_list.py       the county's monthly .xlsx -> a checklist of pages to save
build/
  story_notes.py       monthly summary -> reporting notes
  digest.py            what the latest run added, for the newsroom
  add.py               add a reply or an editor's note without editing JSON
  config.py            editorial defaults: allow-list, streak threshold, Follow Up mode
  status.py            inspection -> status (pure)
  place.py             county address -> mailing-address community (pure)
  notes.py             checks editorial/notes.json, WPR's dated notes on a record
  build_public.py      archive -> lookup data
  build_month.py       archive -> monthly summary
web/                   the embed
  src/config.js        reader-facing defaults and feature switches
  src/wording.js       every sentence the embed says about an inspection
  src/glossary.js      WPR's one-line notes on what each food code section covers
  src/search.js        search, A-Z bar, did-you-mean
  src/Glance.jsx       "Marathon County at a glance" monthly panel
  src/Timeline.jsx     visits over time, on each record
  src/Card.jsx         one-restaurant status card for stories
tests/                 pytest; fixtures/ holds the saved pages and the invented demo archive
```

## Setup

Windows, PowerShell. Python 3.13 or newer, Node 24.

```powershell
python -m pip install -r requirements.txt
```

```powershell
python -m playwright install chromium
```

```powershell
npm --prefix web install
```

## Tests

```powershell
python -m pytest tests -q
```

With the demo build in `web/dist` (see the next section, then
`npm --prefix web run build`), this also drives the embed in a real browser:
behaviour at desktop and phone width, an axe-core accessibility audit of
every state, and a run at county scale on 400 synthetic restaurants.
Without that build those tests are skipped.

```powershell
npm --prefix web test
```

## See the embed locally with invented data

```powershell
python -m demo.make_launch_demo
python -m build.build_public --archive out/demo_archive --notes tests/fixtures/demo_notes.json --replies tests/fixtures/demo_replies.json --demo --small-month 10 --date 2026-11-30
```

```powershell
python -m build.build_month --all --archive out/demo_archive
```

```powershell
npm --prefix web run dev
```

Then open http://localhost:5173. The dashed banner at the top marks the data
as invented.

## Running the scraper

Each run walks the facility list, opens every facility that is new or whose
last-inspection date has moved, fetches the reports not yet archived, and
writes one file per Facility ID.

```powershell
python -m scraper.run --pick-sample 40 --sample-file sample.json
```

```powershell
python -m scraper.run --sample-file sample.json
```

```powershell
python -m scraper.run
```

The first writes a spread of 40 facilities across the list. The second
archives only those. The third archives everything and is refused until
`FULL_BACKFILL_APPROVED` is set in `scraper/config.py`.

Then build from the real archive:

```powershell
python -m build.build_public
```

```powershell
python -m build.build_month --all
```

### Archiving pages saved by hand

While the portal refuses the scraper, a person can still build the archive
from their own browser. This uses the same parsers, checks and append-only
writer, and makes no network requests.

1. In Chrome or Edge, open a restaurant on the
   [county portal](https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/module_facilities.xsp?module=Food).
2. Save the facility page: Ctrl+S, "Webpage, HTML Only", into an empty folder.
3. Open each inspection in its history and save each report into the same
   folder. File names do not matter.
4. Repeat for as many restaurants as you like (up to 40 while the hold is on).
5. Run:

```powershell
python -m scraper.import_saved C:\path\to\folder
```

Nothing is written unless every page passes. If a report is missing, the
message names the restaurant and the inspection dates still to save. This is
also the way to capture a Follow Up report for a test fixture.

The import stops at the first gap. To see every gap at once, without writing
anything:

```powershell
python -m scraper.import_saved C:\path\to\folder --check
```

#### Working from the county's monthly list

The county answers WPR's monthly records request with an `.xlsx` of visits:
place, address, visit type and date, with no findings. It cannot feed the
archive, but it says which places to open. This turns it into a checklist,
A to Z, and ticks the visits the archive already holds:

```powershell
python -m scraper.county_list C:\path\to\county.xlsx -o out\checklist.md
```

Add the same file to the check to see which listed places have no page in
the folder yet:

```powershell
python -m scraper.import_saved C:\path\to\folder --check --county-list C:\path\to\county.xlsx
```

A place on the list is matched to a saved page or an archived record by name
and street address. That match only sorts the report; it archives nothing and
joins no records. The whole month, step by step, is in
[docs/monthly-runbook.md](docs/monthly-runbook.md).

### Notes for the monthly story

```powershell
python -m build.story_notes 2026-11
```

Prints a fact sheet for one month: totals, the most-cited priority sections
(no names attached), and the two lists that may name a restaurant. Add
`-o notes.md` to save it. Where a restaurant named there has a reply printed
on its record, the note says so and which inspection it answers; the reply's
words are not repeated.

### Adding an editor's note to a record

The quick way asks for each field, checks it and writes the file after a yes:

```powershell
python -m build.add note
```

Or edit the file by hand:

`editorial/notes.json` holds dated notes in WPR's own words, keyed by
Facility ID. A note appears on that record under `Note from Wausau Pilot &
Review` and its date. It never changes the county's record or the status.

```json
{
  "RMEH-XXXXXX": [
    { "date": "2026-12-01", "text": "One or two plain sentences." }
  ]
}
```

Then rebuild (`python -m build.build_public`). A note for a Facility ID that
is not in the archive, a bad date, or empty text stops the build.

### Printing a restaurant's reply beside its record

The quick way lists the restaurant's inspections, asks who sent the reply and
how that was confirmed, shows the reply as it will print with its word count,
and writes the file after a yes:

```powershell
python -m build.add reply
```

It applies the same checks as the build, so an entry it accepts will not stop
a build. Every answer can also be given as an option
(`python -m build.add reply --help`). Or edit the file by hand:

`editorial/replies.json` holds replies from restaurants, keyed by Facility ID.
A reply appears on that record under `Reply from the restaurant`, with who
sent it and which inspection it answers. It never changes the county's
record or the status.

```json
{
  "RMEH-XXXXXX": [
    {
      "about": "2026-11-12",
      "received": "2026-11-20",
      "from": "Full name, owner",
      "confirmed": "Phone call to the number on the license; spoke to the owner.",
      "text": "What the restaurant wants readers to know, up to 200 words."
    }
  ]
}
```

- `about` is the date of the inspection the reply answers. It must be an
  inspection stored under that Facility ID.
- `confirmed` is how the newsroom checked who sent it: by email or by a phone
  call. It is required and is never published.
- A reply may be lightly edited for brevity and clarity, and the page says
  so. Do not change what it means.
- Do not print criticism of the inspector, or anything abusive or
  promotional. The build cannot judge that; the editor adding the reply does.
- A reply stays for as long as the inspection it answers is shown. There is
  nothing to remove later.

Then rebuild. A reply for an unknown Facility ID or inspection date, an
unnamed sender, a missing `confirmed`, or more than 200 words stops the build.
Shereen approved this on 2026-12-15 and set these rules: see DECISIONS.md.

### While the lookup is still filling in

Three values in `build/config.py` cover a launch with only some of the county
archived:

- `LOOKUP_COMPLETE = False`: the page says how many restaurants it holds so
  far, and tells a reader whose search finds nothing that the restaurant has
  not been added yet. Set it to `True` after a full pass of the county's list.
- `STALE_AFTER_DAYS = 45`: when no record has been added for longer than
  this, the page says so above the search and points to the county's site.
- `SMALL_MONTH = 10`: a month with fewer inspections is shown as a count
  ("2 of 5"), not a percentage, in the lookup, the story graphics and the
  story notes.

### Before publishing from a new archive

```powershell
python -m build.check
```

Prints what the archive holds and what a person should look at first:
facility types and whether each is published, communities read from the
addresses, food code sections with no reader note, records that share a name
or address. It changes nothing. The workflow runs it on every archive build
and puts the result on the run's summary page; anything under "Must fix"
stops the run before the deploy.

### What's new since the last run

```powershell
python -m build.digest
```

Lists every inspection the latest run added to the archive, A to Z, with the
county's style of summary line. It is for the newsroom, not for publication.
`--since 2026-12-01` widens the window. On a scheduled or manual scrape the
same digest appears on the run's summary page in GitHub Actions.

### What makes a run fail

By design there is one correct path and no fallback. A run raises, and the
workflow stops before committing or deploying, when:

- the portal answers anything but 200, or shows a bot check;
- a selector matches nothing;
- a violation category is not Priority, Priority Foundation or Core;
- an observation tag is not REPEAT or CORRECTED DURING INSPECTION;
- an inspection type is not Routine, Pre-inspection or Follow Up;
- a report has a section other than Observed or Corrected violations;
- a history line's counts disagree with the parsed report;
- a report links back to a different facility;
- an archived inspection reappears with different content, or the county's
  summary line for it has changed;
- the run would fetch more facilities than the backfill hold allows;
- the archive has no in-scope facility to publish.

When one raises, look at the page it names. Extend the known lists in
`scraper/config.py` only on purpose.

## Workflow

`.github/workflows/scrape.yml`, started by hand from the Actions tab:

- **data = archive** (default): test, scrape, build, commit new archive
  records, deploy. Untick **scrape** to rebuild and redeploy without
  touching the portal.
- **data = demo**: build and deploy the invented demo data. No scrape.

The weekly cron is in the file, commented out.

If an archive run fails, the workflow opens an issue titled `Inspections run
failed` with a link to the run, or adds a comment to that issue if it is
already open. GitHub emails everyone watching the repository, so the people
who should hear about it need to watch it (the **Watch** button, `All
activity` or `Issues`). The live lookup keeps its last good data.

## Embedding in WordPress

In a Custom HTML block, one line:

```html
<script src="https://rowanflynnpilot.github.io/wpr-inspections/embed.js" async></script>
```

The script puts the lookup in an iframe where the tag sits and keeps the
iframe exactly as tall as its content. To open on one record, add
`data-record="<Facility ID>"` to the tag.

On the page that holds the lookup, each record has its own address:
`<page address>#record=<Facility ID>`. Opening a record puts that in the
address bar, "Copy link to this record" copies it, and a story can link to
it. The reader's Back button closes the record.

If the site has a header that stays fixed to the top of the window, give its
height in pixels so the lookup is not scrolled underneath it:

```html
<script src="https://rowanflynnpilot.github.io/wpr-inspections/embed.js" data-offset="90" async></script>
```

For a story about one restaurant, the same script with `data-card` shows a
compact card with just that restaurant's current status and a link to its
full record:

```html
<script src="https://rowanflynnpilot.github.io/wpr-inspections/embed.js" data-card="FACILITY-ID" async></script>
```

For a sidebar or the foot of a story, `data-mode="search"` shows a small
search box that opens the full lookup with the search filled in:

```html
<script src="https://rowanflynnpilot.github.io/wpr-inspections/embed.js" data-mode="search" async></script>
```

Set `LOOKUP_PAGE_URL` in `web/src/config.js` to the WordPress page that
holds the lookup, so the card and the search box both lead there.

#### The day the WordPress page exists

1. Make the page, add a Custom HTML block, paste the first line above, and
   publish. Use a full-width or one-column template if there is one: at
   article width (about 780 pixels) the lookup shows one column, list first,
   then the record in its place.
2. Set `LOOKUP_PAGE_URL` in `web/src/config.js` to that page's address, run
   the tests, push and deploy. Story cards and the small search box then lead
   to the page.
3. Check on the published page, on a phone and a computer: the lookup has no
   scrollbar of its own; opening a record changes the address bar to
   `#record=...`; that address opens the record in a new tab; "Back to
   search" returns to the list.

If WordPress removes the `<script>` line when the page is saved (it does for
accounts that may not post unfiltered HTML), an administrator has to save the
block, or use the plain frame below. The plain frame works everywhere but has
a fixed height and its own scrollbar, and record addresses stay inside it:

```html
<iframe src="https://rowanflynnpilot.github.io/wpr-inspections/" title="Restaurant inspections lookup" style="width:100%;height:1400px;border:0" loading="lazy"></iframe>
```

A plugin that delays or combines scripts is fine: the script finds its own
tag either way.

- Test page that stands in for an article:
  https://rowanflynnpilot.github.io/wpr-inspections/embed-test.html
- On the lookup's own address (not embedded), a record is `#<Facility ID>`.
- Each record prints cleanly (the "Print this record" button, or Ctrl+P).

## Before launch

Open decisions are in `DECISIONS.md`, "Open: needs a person". In order:

1. Save five restaurants by hand and import them
   ([docs/monthly-runbook.md](docs/monthly-runbook.md)), including a Follow
   Up where a violation persisted. Add that report to `tests/fixtures/` and
   confirm the Follow Up parsing against it. Look at any check that raises.
2. Import one full month from the county's list. Time it.
3. Shereen confirms or changes the editorial defaults (wording for a
   Priority Foundation-only result, the streak length, which facility types
   appear, how a Follow Up changes status, the small-month minimum) and an
   editor reads `COPY_REVIEW.md`.
4. Make the WordPress page and set `LOOKUP_PAGE_URL` (see "Embedding in
   WordPress").
5. Replace the demo build on Pages with the real archive: run the workflow
   with data set to `archive` and scrape unticked.
6. If the county ever supplies a fuller export or permits the reader, the
   hand-saving goes away. Until then the backfill hold and the commented
   cron stay as they are.
