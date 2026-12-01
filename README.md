# wpr-inspections

Restaurant inspection lookup and monthly story data for
[Wausau Pilot & Review](https://wausaupilotandreview.com).

The project archives food inspection reports posted by the Marathon County
Health Department and presents them using the county's own severity, repeat
and corrected-on-site labels. It does not score, grade or rank restaurants.

- `CLAUDE.md`: source notes, data model, editorial rules.
- `DECISIONS.md`: every default chosen during the build and how to change it.

## Status (2026-11-30)

The code is complete and tested. It has **not** run on real data.

| Part | State |
| --- | --- |
| Parsers | Tested against three real pages: list page 1, one facility, one routine report. |
| Follow Up reports, list pages 2 to 12 | Written to the structure in `CLAUDE.md`. Not yet checked against a real page. |
| Scraper | Stops at the first request: the county portal refuses automated clients. See `DECISIONS.md`, "Portal access". |
| Archive writer, status, public data, monthly summary | Tested. Build tests use invented data in `tests/fixtures/demo_archive/`. |
| Embed | Built and checked at desktop and phone width with the invented data. |
| Workflow | Manual trigger only. Never run. |
| GitHub Pages | Not enabled: not available for a private repository on this plan. |

## How it fits together

```
county portal -> scraper/ -> archive/facilities/<facility_id>.json   (committed, append-only)
                                  |
                                  +-> build/build_public.py -> web/public/data/index.json
                                  |                            web/public/data/facility/<id>.json
                                  |                            web/public/data/meta.json
                                  +-> build/build_month.py  -> web/public/data/month/<YYYY-MM>.json
                                                                     |
                                                web/ (React/Vite) ---+-> GitHub Pages -> WordPress iframe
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
build/
  config.py            editorial defaults: allow-list, streak threshold, Follow Up mode
  status.py            inspection -> status (pure)
  build_public.py      archive -> lookup data
  build_month.py       archive -> monthly summary
web/                   the embed
  src/config.js        reader-facing defaults
  src/wording.js       every sentence the embed says about an inspection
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

```powershell
npm --prefix web test
```

## See the embed locally with invented data

```powershell
python -m build.build_public --archive tests/fixtures/demo_archive --demo
```

```powershell
python -m build.build_month --all --archive tests/fixtures/demo_archive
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

## Embedding in WordPress

Once Pages is live, in a Custom HTML block (replace the URL):

```html
<iframe id="wpr-inspections" src="https://OWNER.github.io/wpr-inspections/"
        title="Restaurant inspections" style="width:100%;border:0;min-height:900px"></iframe>
<script>
  window.addEventListener('message', function (e) {
    if (e.data && e.data.type === 'wpr-inspections:height') {
      document.getElementById('wpr-inspections').style.height = e.data.height + 'px';
    }
  });
</script>
```

A story can link straight to one record: add `#<Facility ID>` to the URL.

## Before launch

See the end of `DECISIONS.md` section "Open: needs a person". In short:

1. Settle access with the Health Department. Nothing can be scraped until then.
2. On the first permitted run: scrape the 40-facility sample, look at any
   check that raises, and save fixtures for a Follow Up (one where a
   violation persisted) and a later list page.
3. Confirm or change the four editorial defaults.
4. Choose how to host the embed (public repository or a plan with private Pages).
5. Lift the backfill hold, run the backfill, switch on the cron.
