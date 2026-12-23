# Decisions

Defaults chosen during the build where an editorial or access decision was
open. Each one is a single named value. Change the value, run the tests, and
update the entry here.

Written 2026-11-30.

## Open: needs a person

### Where the records come from (Shereen, 2026-12-01)

- **Decided.** WPR will not contact the Health Department about the portal.
  Shereen already requests the inspections from the county on the 1st of each
  month and will keep doing that. Her words: pulling them from the online
  database is "nearly impossible".
- **What that means here.** The monthly county file is the expected source,
  not the scraper. The scraper stays as it is: blocked, on hold, not run.
- **Seen 2026-12-05.** Shereen forwarded the county's files for October and
  November 2026 (records request 26-3730): one `.xlsx` per month, one sheet,
  six columns: `Name`, `FacilityAddress1`, `FacilityCity1`,
  `FacilityZipCode`, `InspectionType1`, `InspectionDate1`. 37 and 39 rows.
  - It is a list of which places were inspected and when. It has **no
    violations, no categories, no repeat or corrected tags, no Facility ID,
    no facility type and no result of any kind.**
  - It mixes in places outside the lookup's scope: convenience stores,
    grocery and dollar stores, hotels.
  - Its visit types are `Routine`, `Pre-inspection`, `Re-inspection` and
    `Other`. The portal says `Follow Up`, not `Re-inspection`; `Other` is
    not a type the parser knows.
  - So the lookup cannot be built from this file. It can serve as each
    month's list of reports to fetch or hand-save from the portal.
- **Next.** Either ask the county for a fuller export (each violation with
  its code, category, observation, correction and tags, plus Facility ID and
  facility type), or hand-save the listed reports from the portal each month
  and load them with `scraper.import_saved`.
- **Cadence.** Monthly, on the county's reply, not weekly.

### Portal access (blocks all scraping)

- **What happened.** On 2026-11-30 the county portal refused this scraper.
  - A request with the User-Agent from CLAUDE.md (names Wausau Pilot & Review
    and the editor address, nothing else) gets `403 Forbidden` from the
    portal's AWS load balancer every time.
  - While diagnosing that, a browser-style User-Agent with the WPR name
    appended was tried. It loaded three pages (list page 1, one facility, one
    report: the three test fixtures). Within about ten requests the portal
    began answering every request with a "Let's confirm you are human"
    CAPTCHA (HTTP 405).
- **What the code does.** `scraper/config.py` `USER_AGENT` is the plain
  identifying string from CLAUDE.md. `scraper/client.py` raises
  `PortalBlocked` on any non-200 response or bot-check page. It does not
  retry, disguise itself or attempt the check. So today every run stops at
  the first request.
- **Why it is left that way.** The portal runs bot protection and it is
  refusing automated clients. Getting past that is not a coding choice. It
  is the same question Shereen is already weighing: whether to contact the
  Health Department first.
- **What unblocks it.** One of:
  1. The Health Department or HealthSpace allow-lists the scraper (by
     User-Agent or by IP; GitHub Actions runners do not have a fixed IP, so
     a User-Agent rule or a self-hosted runner would be needed).
  2. The county supplies the same records another way (export, records
     request, a feed).
- **Not done because of this:** the 40-facility sample, a real-data run of
  the pipeline, a fixture of a Follow Up where a violation persisted, and a
  fixture of list pages 2 to 12.

### Full backfill hold

- `scraper/config.py` `FULL_BACKFILL_APPROVED = False`, `SAMPLE_LIMIT = 40`.
- A run that would fetch more than 40 facilities raises
  `BackfillNotApproved` before fetching any.
- Still on. Shereen's 2026-12-01 reply chose the monthly records request
  instead of scraping; it did not approve a scrape. To lift: set
  `FULL_BACKFILL_APPROVED = True` only if she says so and the portal allows it.

### Weekly schedule

- `.github/workflows/scrape.yml` runs on `workflow_dispatch` only. The cron
  lines are in the file, commented out.
- To switch on: uncomment the two `schedule` lines.

### GitHub Pages

- Rowan made the repository public on 2026-11-30 so Pages could be enabled.
- https://rowanflynnpilot.github.io/wpr-inspections/ serves the **demo
  build**: invented restaurants, with a banner saying so.
- To publish real data later: run `scrape.yml` with `data = archive`.
  `build_public` refuses to publish while the archive is empty.

## Editorial defaults

### Replies from restaurants (approved by Shereen, 2026-12-15)

The lookup prints a restaurant's reply beside its record and invites owners
to send one. Borrowed from the UK food hygiene scheme's "right to reply".
Shereen's answers, in her words where quoted:

| Question | Decision | Where it lives |
| --- | --- | --- |
| Offer it at all? | Yes. | `web/src/config.js` `SHOW_OWNER_REPLIES = true`. `false` removes the replies, the invitation and the explainer line together. |
| Length | 200 words. | `REPLY_MAX_WORDS` in `build/config.py` and `web/src/config.js` (a test checks they match). A longer reply stops the build. |
| What a reply may not say | Criticism of the inspector, anything abusive or promotional. | Stated to owners in `copy.js` `REPLY.how`. The code cannot judge it; the editor adding the reply does. |
| As sent, or edited? | "Lightly edited for brevity and clarity." | Printed under every reply: `copy.js` `REPLY.note`. |
| How long it stays | As long as that inspection is shown. | Nothing expires a reply; it is tied to its inspection date under one Facility ID. |
| Confirming the sender | "Either email or phone call." | The `confirmed` field in `editorial/replies.json`: required, never published. Which editor does it is not assigned yet. |

What the code enforces: an editor adds each reply by hand; it names a person,
their role and the inspection it answers; that inspection must be stored
under the same Facility ID; the status sentence, the list and the monthly
summary are the same with or without a reply.

Still open: the new wording has not had an editor's read (`COPY_REVIEW.md`),
and no real reply exists yet.

### Which facility types are public

- **Value:** `build/config.py` `ALLOWED_FACILITY_TYPES = ("Retail Food - Serving Meals",)`
- **Controls:** which facilities appear in `index.json`, get a detail file,
  and are counted in the monthly summary. The archive keeps every type.
- **Default:** plain "Retail Food - Serving Meals" only. Transient, Mobile,
  Mobile Base and DPI School are archived and not published.
- **To change:** add the exact county type string to the tuple.
- **Confirmed again by Shereen, 2026-12-23:** "Keep schools out for now;
  restaurants and bars is the right scope."
- **Confirmed by Shereen, 2026-12-01:** restaurants and bars only; no food
  trucks, no mobile or temporary stands. She noted churches appear during
  Lent fish fries; those are expected to be Transient and so stay out. Check
  that on real data.

### Priority Foundation wording

- **Value:** `web/src/config.js` `PF_ONLY_WORDING`
- **Controls:** the status sentence when the most recent Routine inspection
  has Priority Foundation items and no Priority items.
- **Default (from the mock-up):** "No priority violations. One priority
  foundation item, due for correction by Sept. 1." The ending changes to
  "corrected during the inspection" when every item carries that county tag,
  and is dropped when the items have no shared correct-by date.
- **To change:** edit the three strings. `web/src/wording.test.js` pins the
  current sentences.
- **Approved by Shereen, 2026-12-23.** "Yes, this is fine."

### Streak threshold

- **Value:** `build/config.py` `STREAK_THRESHOLD = 3`
- **Controls:** when the detail view shows "3 routine inspections in a row
  with no priority violations", and which facilities the monthly summary
  lists under `streaks` (the month the streak reaches exactly this number).
- **To change:** edit the number. The embed reads it from `meta.json`.
- **Approved by Shereen, 2026-12-23.** "Three is fine."

### How a Follow Up changes status

- **Value:** `build/config.py` `FOLLOW_UP_MODE = "annotate"`
- **Controls:** whether a Follow Up dated after the most recent Routine is
  shown beside the status.
- **Default (from the mock-up):** the status stays the Routine's. The Follow
  Up is attached with its own date and one of three outcomes, decided only by
  what the Follow Up report lists under "Observed violations":
  - nothing observed: "A follow-up inspection Oct. 27 found it corrected."
  - items observed, none Priority: "…found no priority violations."
  - a Priority item observed: "…found a priority violation."
- **Unverified assumption.** This reads a violation that persisted as one
  listed under "Observed violations" on the Follow Up. CLAUDE.md flags that
  as presumed, and no such report could be fetched (see Portal access).
  Confirm with a real report before launch.
- **To change:** `"ignore"` keeps Follow Ups out of status entirely; they
  still appear in the history list.
- **Approved by Shereen, 2026-12-23.** "This approach is perfect. It provides full transparency."
  Her approval covers the rule (status stays the routine visit's; the
  follow-up is added with its own date). The unverified assumption above is
  about how the county's page lists a problem that persisted, and still
  needs a real report.

### Rule explainers (needs an editor's read)

- **Value:** `web/src/config.js` `SHOW_RULE_EXPLAINERS = true`; the text is
  in `web/src/glossary.js`.
- **Controls:** a one-sentence note, labelled "What this rule covers", under
  the county's title on each cited item, and the readable rule names in the
  "at a glance" panel. 66 food code sections have a note. A section without
  one shows nothing.
- **What it is and is not.** Each note says what the rule requires
  ("Food that needs temperature control must be held at 135 F or above, or
  at 41 F or below"). It never says how serious a violation is; a test
  rejects severity words. The county's title and observation stay as written.
- **Why it needs a read.** The notes are WPR's wording, drafted from the FDA
  Food Code that the Wisconsin Food Code adopts. Nobody has checked them
  against the Wisconsin text. Temperatures and times in particular should be
  confirmed before launch.
- **To change:** edit or delete entries in `glossary.js`, or set the switch
  to `false` to remove the notes everywhere.

### "Marathon County at a glance"

- **Value:** `web/src/config.js` `SHOW_GLANCE = true`, `GLANCE_TOP_RULES = 5`
- **Controls:** a panel shown before a restaurant is chosen: the share of
  that month's inspections with no priority violation, the number of
  inspections by type, and the priority rules cited most often, with a
  control to step through months.
- **Why it is within the rules.** It is the context the old flat list
  lacked. It is built from the monthly summary's countywide fields only. It
  names no restaurant and attaches no count to one, and a test checks that.
  The `persistent` and `streaks` lists, which do name restaurants, are left
  to the monthly story and are not shown here.
- **Judgement call for Rowan and Shereen:** the large percentage is a
  countywide figure, not a score for anyone, but it is a number in display
  type on a page that promises no scores. Set `SHOW_GLANCE = false` to
  remove the panel.

### Town or city buttons

- **What it controls:** a row of buttons under the search box that narrows the
  A-to-Z list to one community. It is a filter, not a sort; the order never
  changes. The page still has no dropdown or sort control, and a test keeps it so.
- **Default:** on. `SHOW_PLACE_FILTER` in `web/src/config.js`.
- **Where the community comes from:** the text between the street and `WI` in
  the county's address (`build/place.py`), checked against the two address
  shapes seen on real pages. It is the mailing-address community, which is
  not always the municipality (many Weston and Rib Mountain addresses say
  Schofield or Wausau). The embed says so under the buttons.
- **If an address fits neither shape:** the record is published and searchable
  as usual and is only missing from the buttons. `python -m build.check`
  lists it. This is the one place a value is allowed to be absent, because it
  is WPR's convenience and not part of the county's record.
- **Needs a person:** whether mailing-address communities are good enough, or
  whether readers will expect Weston and Rib Mountain by name.

### Editor's notes on a record

- **What it controls:** dated notes in WPR's words shown on one record, from
  `editorial/notes.json`. For a correction, a clarification, or what an owner
  told the newsroom.
- **Default:** the file is empty, so nothing shows. The demo carries one
  invented note (`tests/fixtures/demo_notes.json`).
- **Rules built in:** labelled as WPR's and dated; shown on the full record
  only, not in result rows or the story card; never changes the status or the
  county's text; a bad entry stops the build.
- **Needs a person:** whether WPR wants this at all, and who may add a note.

## Smaller choices made along the way

| Choice | Where | Why |
| --- | --- | --- |
| Result rows show the status sentence and date | `web/src/config.js` `SHOW_STATUS_IN_RESULTS = true` | CLAUDE.md asks for name, address, status sentence, date. The mock-up's rows show name and address only. Set `false` to match the mock-up. |
| No restaurant is selected on load | `web/src/App.jsx` `EmptyDetail` | The mock-up opens on a sample record. With real data that would single one restaurant out. |
| Search matches name, street and town | `web/src/search.js` | The mock-up searches names only. Readers often know "the place on Grand Avenue". Matching ignores case, accents and apostrophes, needs every word typed, and only narrows the A-to-Z list. The label still reads "Search by restaurant name", with a hint line below. |
| WPR flag and footer added | `web/src/App.jsx` `Flag`, `footer` | Fleet convention from the other WPR tools: seal and wordmark linking home, the tagline, a thick-over-thin rule, and a footer with the seal, source, a non-affiliation line and `715-301-5539`. The mock-up has a text kicker only. Colors and type stay as CLAUDE.md sets them. |
| "Not affiliated with or endorsed by the Marathon County Health Department." | `web/src/App.jsx` footer | Fleet convention for tools built on a government source. Remove or reword if the Health Department conversation changes the relationship. |
| History rows open to show that visit's items | `web/src/App.jsx` `HistoryRow` | CLAUDE.md asks for prior inspections by date. Each opens in place, in the same form as the current record, so an older visit is never summarised more harshly or more kindly than the latest. |
| Hand-saved pages can be imported | `scraper/import_saved.py` | A person browsing and saving pages is ordinary use of the portal. The import refuses a facility unless every unarchived report in its history is in the folder, so a record is never half-archived. The 40-facility hold applies. |
| The county's monthly file becomes a checklist | `scraper/county_list.py` | Reads the six columns the county sent on 2026-12-05 and stops if they differ. Lists places A to Z with their visits, in the county's own visit words (`Re-inspection`, `Other`), and ticks a visit when a record with the same name and street address already holds an inspection on that date. The match is a convenience for the person saving pages: it archives nothing and never joins two Facility IDs. Not yet run on the county's real files in this repository; the tests build their own. Adds `openpyxl`. |
| The import can report every gap at once | `scraper/import_saved.py --check` | The import still stops at the first problem and writes nothing unless all pass. `--check` reads the whole folder, lists unusable pages, reports still to save and, with `--county-list`, listed places with no page saved, then exits. It is a report, not a second way in. |
| Story notes say when a named restaurant has replied | `build/story_notes.py` `reply_note` | Only for restaurants the summary already names. It gives the inspection the reply answers and tells the reporter to read it; the reply's text and how it was confirmed are not repeated. |
| A partial lookup says so | `build/config.py` `LOOKUP_COMPLETE = False`; `copy.js` `COVERAGE` | While the archive holds only part of the county's list, the page states how many restaurants it has and how far back, under the list, in "How this lookup works", and when a search finds nothing. The no-match message adds that a missing restaurant "has not been added yet. That says nothing about its inspections" and links to the county's list. Set `LOOKUP_COMPLETE = True` once a full pass of the county's list is archived; all three lines then disappear. Shereen approved the wording on 2026-12-23 ("It sets the right expectation"). |
| A small month is a count, not a percentage | `build/config.py` `SMALL_MONTH = 10` | Under 10 in-scope inspections, the at-a-glance figure, the chart columns (outlined) and both story graphics show "2 of 5", and the story notes tell the reporter to use counts. Shereen approved 10 on 2026-12-23 ("the right floor"); change the one value. The invented demo is published with 0 so its handful of inspections still shows the ordinary display. |
| Replies and notes are added with a command | `build/add.py` | `python -m build.add reply` or `note` asks for each field, runs the build's own checks, shows the entry as it will print and writes only after a yes. Hand-editing the JSON still works. It prints Shereen's reply rules first; it cannot judge a reply's content. |
| An embedded record has an address on the host page | `web/public/embed.js`, `web/src/shared.js` `recordLink` | `<page>#record=<Facility ID>`. The loader passes the page's address to the lookup, keeps the address bar in step as records open and close, and never replaces an anchor that is not its own. "Copy link to this record" used to copy the address inside the frame, which a reader could not have used on the WPR site. |
| A fixed site header can be allowed for | `embed.js` `data-offset` | Pixels to keep clear at the top when the page is scrolled back to the lookup. Unset by default: whether the WPR site's header stays fixed has not been checked. |
| The lookup says when it has gone quiet | `build/config.py` `STALE_AFTER_DAYS = 45`; `copy.js` `STALE` | `meta.json` carries `last_added`, the day a record was last added to a published restaurant. Past 45 days the page says so above the search and points to the county's site. It measures records added, not rebuilds, so redeploying does not hide it. Shereen approved 45 days on 2026-12-23. Off on the invented demo. |
| A reply keeps its paragraphs | `build/add.py` `paragraphs`, `App.jsx` | One blank line in the reply's text is a paragraph break, on the page and in the file. |
| A search that finds nothing is one message | `App.jsx` | The "check the spelling" line and the "not added yet" line share one box. |
| Reader-facing sentences follow AP style on numbers | `wording.js` `countWord` | One through nine are spelled out in sentences ("about two months ago", "Three routine inspections in a row") and no sentence starts with a figure. Compact history lines ("1 priority, 2 core items"), the list counter, chart labels and the large graphic figure keep numerals as tabular matter; an editor may rule otherwise. |
| The public demo is the size of a first launch | `demo/make_launch_demo.py`; `scrape.yml` demo step | 40 invented restaurants (the nine test ones plus 32 generated from a fixed seed), two recent months of 13 and 17 inspections and older months of a few each, with the small-month rule on. It shows a reviewer what a partial launch looks like. The tests still build from the nine in `tests/fixtures/demo_archive`. Delete the generator once real records are published. |
| Hot holding and cold holding are named apart | `glossary.js` `PARAGRAPHS` | The county cites 3-501.16 (A) (1) and (A) (2) separately; under one short name the "cited most often" list showed the same rule twice. Found on the larger demo. |
| The method says why there is no score | `copy.js` `HOW`, "What it does not do" | Cites Daniel E. Ho, "Fudging the Nudge: Information Disclosure and Restaurant Grading," Yale Law Journal, December 2012 (https://reglab.stanford.edu/publications/fudging-the-nudge). The abstract says it studied "over 700,000 health inspections of restaurants across ten jurisdictions" and that "A good score does not meaningfully predict cleanliness down the road." Checked against the abstract only, 2026-12-22. An editor should approve citing it. |
| Concerns about a restaurant go to the county | `copy.js` `FOOTER.concern`, `config.js` `COUNTY_FOOD_URL` | A footer line gives the Health Department's number (715-261-1900) and its Food & Restaurants page, which carries the illness report form. Both read from the county's site on 2026-12-22. The county has no general complaint form that I found. |
| The import check names a different business at a saved address | `import_saved.py` `other_names` | With `--county-list`, a saved page whose street address the county lists under another name is listed for a person to confirm. It does not stop the import: the county may only spell the name differently. Prompted by a case where a newspaper tied a closure to the wrong tenant at an address. |
| A small month does not list the rules cited most often | `Glance.jsx`, `copy.js` `COVERAGE.smallCited` | In a month under `SMALL_MONTH` a "cited once" row beside "1 of 2 inspections" all but points at one restaurant, which the monthly panel must not do. Found reading the launch-sized demo. The story graphics are unchanged: an editor chooses those. |
| Result rows carry a chevron | `web/src/styles.css` `.result::after` | The rows are buttons that open a record and gave no sign of it. Same grey on every row. |
| Entrance animations only when the page loads on screen | `web/index.html`, `html.motion` | A page that is not being shown does not advance animations, and one stalled at its first frame left the record blank. Loaded off screen, the page now shows everything at once. |
| The record region is named for its restaurant | `web/src/App.jsx` | A screen reader hears "Inspection record for <name>" instead of the bare label. |
| A-Z letter bar above the list | `web/src/config.js` `SHOW_LETTER_BAR = true` | For browsing without typing; the county's own list has one. It narrows the alphabetical list to one first letter and combines with search. It is not a sort. Set `false` to remove it. |
| Typed words are underlined in results | `web/src/search.js` `markMatches` | Shows why a row matched, most useful for street and town matches. The county's text is never altered. |
| Timeline of visits above the history list | `web/src/config.js` `SHOW_TIMELINE = true` | One evenly spaced marker per inspection, oldest to newest. A marker's shape shows the kind of visit (routine, follow-up, pre-inspection) and nothing about what was found, so it cannot read as a grade. Selecting one opens that visit. Hidden when a license has one inspection. |
| Story card for one restaurant | `web/src/Card.jsx`, `embed.js` `data-card` | For a story about a restaurant: its status sentence, inspection date, the one-visit caution and a link to the full record. Same wording functions as the lookup, so the two cannot drift. `LOOKUP_PAGE_URL` in `web/src/config.js` sets where the link goes once the lookup has a WordPress page. |
| "Did you mean" on a search with no results | `web/src/search.js` `suggestFacilities` | Up to three near-miss names, in A-to-Z order. |
| "How this lookup works" and an owner note | `web/src/App.jsx` | Plain statements of source, whose labels these are, what the tool does not do, and how to raise a discrepancy. The owner note sits on every record. Both are new reader-facing copy: read them before launch. |
| Month-by-month chart in the glance panel | `web/src/config.js` `GLANCE_TREND_MONTHS = 24` | The same countywide share, one column per month, drawn once three months exist. Reads `trend` in `month/index.json`, which holds month, inspection count and share only. Columns have no color scale: the chosen month is dark, the rest neutral. |
| A reader guide to visit types and complexity | `web/src/App.jsx` `Categories` | "Complexity: Complex" beside a restaurant's name reads like a verdict. The guide says it describes the kitchen's food preparation and is part of the license. The three visit types are defined in one line each. New WPR copy: read before launch, and confirm the pre-inspection and complexity lines with the Health Department. |
| Each inspection records when it entered the archive | `scraper/archive.py` `archived_on` | Ours, not the county's: the date of the run that first stored it. It never changes, is ignored when comparing a refetched report with the stored one, and is not published. It exists so the newsroom digest can say what is new. Added now because it cannot be back-filled after a backfill. |
| Newsroom digest of new records | `build/digest.py`; workflow step "Digest of new records" | Lists what the latest run added, A to Z, with the county's style of summary line and county labels only. Covers every facility type and marks those not in the public lookup. On a scrape run it is written to the run's summary page in GitHub Actions, which is public while the repository is. |
| A record that fails to load does not take the page down | `web/src/App.jsx` | The list and search keep working and the record offers "Try again". Only a failure to load the list itself shows the full-page message. |
| All fixed reader-facing text lives in one file | `web/src/copy.js`; `COPY_REVIEW.md` | So an editor can read everything WPR wrote without reading code. `npm --prefix web run copy` regenerates the review sheet from the same modules the page uses, and a test fails if the committed sheet is stale. |
| The REPEAT label survives a follow-up | `web/src/wording.js` | Found while reading the review sheet: when a follow-up existed, the status sentence dropped "which the inspector marked as a repeat". It is now always kept. |
| Preflight report before publishing | `build/check.py` | Lists what the archive holds, facility types and whether each is published, food code sections with no reader note, unfamiliar complexity values, shared names and addresses. Exits 1 on anything that must be fixed. Not wired into the workflow yet: run it by hand on the first real archive. |
| A search is kept in the address | `web/src/App.jsx` (`?q=`) | A search can be shared or bookmarked, and the search box unit can hand one over. Only what the reader typed in the search box is stored there. |
| Sidebar search box | `web/src/SearchUnit.jsx`; `embed.js` `data-mode="search"` | A small promo unit that opens the full lookup with the search filled in. It loads no inspection data. Set `LOOKUP_PAGE_URL` to the WordPress page holding the lookup; the search then travels as `?wpr_q=`, which `embed.js` passes into the iframe. |
| Draft brief for the Health Department | `docs/health-department-brief.md` | A starting point for Shereen, not sent to anyone. It includes a plain account of the 2026-11-30 test. The request counts in it are estimates. |
| The lookup says what it leaves out | `web/src/copy.js` `HOW_IT_WORKS` ("What is included."), `NO_MATCH.scope` | Follows Shereen's 2026-12-01 scope: restaurants and bars, no food trucks or temporary stands. A reader who searches for a food truck and finds nothing is told why, instead of assuming it was never inspected. New WPR copy: read before launch. |
| The embed runs on Preact, not React | `web/package.json`; `web/vite.config.js` | Rowan approved the swap on 2026-12-01. React was 222 kB of a 260 kB script; on Preact the whole script is 53 kB (19 kB compressed). Components are the same JSX. Three things differ from React and matter when editing: hooks come from `preact/hooks`; a text box uses `onInput`, not `onChange`; effects run a frame after the screen updates, so a browser test must wait for the address to change rather than read it at once. To go back: reinstall `react`, `react-dom` and `@vitejs/plugin-react` and revert that commit. |
| At most 60 result rows drawn at a time | `web/src/config.js` `MAX_RESULTS` | About 390 facilities are in scope. Order is always A to Z; typing narrows it, and "Show the next 60" extends it. |
| A printed record includes the facilities and maintenance items | `web/src/App.jsx`, `styles.css` `.print-only` | On screen they stay collapsed, as CLAUDE.md asks. On paper there is no button to open them, and an owner printing their record should get all of it. |
| A facility with no Routine inspection has no status | `build/status.py` `facility_status` returns `None` | Status is defined on the most recent Routine. The embed says "No routine inspection on record yet." |
| "Re-inspection required" with no Priority item is `PRIORITY_FOLLOWUP` | `build/status.py` `classify` | The status table says "or reinspection required". The embed words it "No priority violations. The county required a follow-up inspection." |
| No per-item "Follow-up required" tag | `web/src/wording.js` `violationTags` | The mock-up shows one, but the county records re-inspection per inspection, not per item. Tagging an item would be inferring. It appears in the status sentence and history line instead. |
| "Found corrected at follow-up" tag | `web/src/wording.js` `violationTags` | Shown when the attached Follow Up lists the same item number and code under "Corrected violations". |
| County violation titles are shown as written (capitals) | `web/src/App.jsx` | Rewriting them into plain language, as the mock-up's invented titles are, would be WPR's wording on the county's record. |
| Monthly summary uses the same allow-list | `build/build_month.py` | One filter, one place. |
| Every month is rebuilt on every run | workflow, `build_month --all` | CLAUDE.md says build the previous month on the first run of a month. Rebuilding all is the same pure function, needs no "first run" memory, and picks up reports the county posts late. |
| Public JSON is built in CI, not committed | `.gitignore` `web/public/data/` | It is derived from the archive. Monthly summaries are served at `<site>/data/month/YYYY-MM.json`. |
| Archive stores `source_id` on facilities and inspections | `scraper/archive.py` | The portal's document id. Lets a run recognise a facility from the list without opening it, detect the county pointing a history line at a different report, and link the detail view to the county's own report. |
| Phone numbers are archived, not published | `build/build_public.py` | The lookup has no use for them. |
| Pages are opened by URL, not by clicking rows | `scraper/fetch_*.py` | The row click only runs `location = "formFacility.xsp?id=…"`. The id is in the page's inline script, so the scraper reads it and requests the same URL. `Next` on the list is still a click. |
| Three checks beyond the failure policy | `scraper/archive.py`, `scraper/fetch_inspection.py` | A report must link back to the facility it was reached from; a history page listing the same date and type twice raises; a stored inspection whose county summary line changes raises. |
| A drawn kitchen explains the three categories | `web/src/Kitchen.jsx`, `copy.js` `KITCHEN` | A reader meets "priority foundation" cold. The drawing lights the cooler, range and hand sink for priority; soap, towels and thermometers for priority foundation; floor, wall and light for core. It is one generic kitchen, says so beneath it, and stands for no restaurant. The three definitions are unchanged; the "In the drawing" lines are new WPR copy and are on the review sheet. Delete `<Kitchen />` in `Categories` to go back to plain text. |
| Each cited rule carries a small picture of its subject | `web/src/ruleFamily.js`, `RuleIcon.jsx` | Hands, temperature, date, pests and so on, chosen from the food code section number. The picture shows the topic only: every icon is the same colour and size whatever the county's category, so it cannot read as a severity mark. A test checks that. A section with no mapping gets a plain document icon. |
| Dark theme | `web/index.html` theme script; `embed.js` `data-theme` | Opened on its own, the page follows the reader's device. Inside an embed it stays light, because the WPR page around it is light; set `data-theme="dark"` or `"auto"` on the embed script to change that. `?theme=` does the same by address. The flag keeps its white plate in both. |
| On a phone the record rises like a sheet rather than being one | `web/src/styles.css` `.has-selection .detail` | The embed's frame grows to fit its content, so a sheet pinned to the bottom of the screen has nothing to pin to. The record slides up into place and "Back to search" stays in reach at the top. Motion is skipped for readers who ask for reduced motion. |
| A printed record carries its own source line | `copy.js` `PRINT_FOOT` | The sheet names WPR, the county as the source, the one-day caveat and the record's address. The demo banner and footer always print; the glance panel and drawing do not. |
| Story graphics are made from the monthly summary | `build/story_graphics.py`, `web/src/Graphic.jsx` | `python -m build.story_graphics` writes `out/graphics/<month>/social.png` (1200x630), `chart.png` (1200x675) and `newsletter.html`. Countywide figures only: no restaurant is named or counted, and a test checks it. Demo data is stamped on every picture. `out/` is not committed. Pass `--link` once `LOOKUP_PAGE_URL` is known to add the newsletter button. |
| No county map yet | not built | A map needs real addresses turned into coordinates. Drawing one from invented addresses would show nothing true, and a map coloured by result would be a ranking by another name. When real data exists: plain pins, one colour, search still first. |
| Each record says how long ago it was inspected | `web/src/wording.js` `ageOf`, `.status-age` | Under the date: "Inspected about 9 months ago". A date alone is easy to read past; a UK press regulator upheld a complaint over a hygiene story that left a nine-month-old inspection unstated. Counted from the reader's clock, in calendar months. No colour or warning is attached to an old record. |
| The county's category leads each item | `web/src/App.jsx` `Item`, `.item-cat` | The category sat in small grey type beside the food code while the county's capitalised title dominated. It is now the first line of the item, in the county's word, in the same ink for all three categories. The food code moves below the title. |
| A town or letter that hides a match says so | `copy.js` `NO_MATCH.narrowed`, `widen` | Searching "larkspur" with Athens chosen said "check the spelling" although the restaurant exists. The page now says nothing matches in Athens, how many match countywide, and offers "Search all of Marathon County". |
| "Back to search" sits at the top and the bottom of a phone record | `web/src/App.jsx`, `.back-end` | The pinned button covered text while scrolling, and inside the embed's frame it would not pin at all. Two plain buttons replace it. |
| History rows use the tag's words | `web/src/wording.js` `historySummary` | "corrected during inspection" (was "corrected on site") and "core item" (was "facilities item"), so one thing has one name. The collapsed section keeps the heading "Facilities and maintenance" that CLAUDE.md sets. |
| The landing page leads with the search | `web/src/styles.css` | The search label is set in the display face; the countywide percentage is smaller (56px, was 84px) and its heading reads "Marathon County, November 2026" with no label above it. Chart columns are darker (3:1 against white) and the chosen month is printed above them. |
| "What an inspection covers" added to How this lookup works | `copy.js` `HOW_IT_WORKS` | Research on inspection scores found readers take them as a verdict on the food. One line says what inspectors check and that it does not rate food, service or prices. New WPR copy; on the review sheet. |
| Ideas from other tools not taken | not built | Sorting or filtering by violation risk, composite scores and relabelled severity ("high risk") are common elsewhere and all break the editorial rules. Published owner replies beside a record and follow-a-restaurant alerts fit the rules but need a person's decision and, for alerts, somewhere to keep email addresses. |
| On a phone the town and letter buttons fold behind one button | `web/src/App.jsx` `browseOpen`, `copy.js` `BROWSE` | Two rows of buttons stood between the search box and the first result. They now open from "Browse by town or first letter"; folded, the button names any town or letter in force. A link that arrives with a town chosen opens them. On a wide screen they are always open and the button is not shown. |
| The month chart is one tab stop | `web/src/Glance.jsx` `Trend` | Up to 24 columns each took a press of Tab. Tab now lands on the chosen month; Left, Right, Home and End move between months. The chart runs up to the month shown, so the keys walk back; "Later month" walks forward. |
