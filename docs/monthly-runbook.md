# Monthly runbook: inspections

How one month's inspections get from the county into the lookup and the
story while the county portal refuses the scraper. Written for whoever does
it that month. Every command runs from the repository folder in PowerShell.

Walked through once on 2026-12-22 with the saved test pages and an invented
county file: every command below ran as written, and steps 1 and 3 to 5 took
seconds each. It has not been run on a real month, so nobody has timed step
2. The first person through should note what was wrong or slow and fix this
page.

**Publishing real records is a launch decision.** Until Shereen says the
lookup is live, stop after step 5: the public page keeps showing the invented
demo data.

## What you need

- The county's `.xlsx` for the month (Shereen's records request).
- Chrome or Edge.
- This repository, with `python -m pip install -r requirements.txt` done once.

## 1. Make the checklist (2 minutes)

```powershell
python -m scraper.county_list C:\path\to\county-november.xlsx -o out\checklist.md
```

`out\checklist.md` lists every place in the county's file, A to Z, with its
visits. A ticked visit is one the archive already holds.

The county's file includes convenience stores, groceries and hotels. Those
are not on the portal's food list of places serving meals. Cross them off.

## 2. Save the pages (the long part)

Make an empty folder for the month, for example `C:\inspections\2026-11`.
For each place on the checklist:

1. Find it on the
   [county portal's food list](https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/module_facilities.xsp?module=Food)
   and open it.
2. Save the restaurant's page: Ctrl+S, "Webpage, HTML Only", into the folder.
3. Open each inspection in its history that the archive does not hold and
   save each report the same way. For a restaurant new to the archive that is
   every inspection listed, not only this month's.

File names do not matter. If the portal shows a puzzle or "verify you are
human" page, answer it yourself in the browser and carry on.

The import takes at most 40 restaurants at a time while the backfill hold is
on. Split a longer month into two folders.

## 3. Check the folder (1 minute, repeat until it passes)

```powershell
python -m scraper.import_saved C:\inspections\2026-11 --check --county-list C:\path\to\county-november.xlsx
```

This writes nothing. It lists, all at once:

- **Fix these first**: pages it cannot use, with the file name and the reason.
- **Reports still to save**: by restaurant, with each date and visit type.
- **On the county's list with no page in the folder**: places still to open,
  or places you crossed off in step 1. This match is by name and street
  address, so a place the county spells differently on the portal shows here
  even when its page is saved. Check those by eye.

- **Same address, different name**: a saved page at an address the county
  lists under another name. Usually a spelling difference. If the business
  really has changed, you have the earlier owner's page: find the new one.

Save what is missing and run it again until the last line reads
`Ready to import.`

## 4. Import

```powershell
python -m scraper.import_saved C:\inspections\2026-11
```

One line per restaurant says how many inspections its record now holds.
Nothing is written unless every page passes.

## 5. Build and look

```powershell
python -m build.build_public
```

```powershell
python -m build.build_month --all
```

```powershell
python -m build.check
```

```powershell
python -m build.digest
```

```powershell
python -m build.story_notes 2026-11 -o out\notes-2026-11.md
```

- `build.check` prints what the archive holds. Anything under "Must fix"
  has to be settled before publishing.
- `build.digest` lists what this import added. Read it against the checklist.
- The story notes are the fact sheet for the monthly story. Where a named
  restaurant has replied, the note says so.

To see the lookup with the new records on your own machine:

```powershell
npm --prefix web run dev
```

## 6. Publish (only once the lookup is live)

Commit the new records and push:

```powershell
git add archive
```

```powershell
git commit -m "Archive November 2026 inspections"
```

```powershell
git push
```

Then on GitHub: Actions, "Scrape, build and deploy", Run workflow, with
**data** set to `archive` and **scrape** unticked. The run tests, builds,
checks and deploys. If it fails, nothing changes on the public page and
GitHub opens an issue titled "Inspections run failed".

## 7. The story

Write from `out\notes-2026-11.md`. Story graphics, if wanted:

```powershell
python -m build.story_graphics --month 2026-11
```

Open each named restaurant's record in the lookup and check it against the
county's report before the story runs.

## When something stops

Nothing here should be worked around. Each message means a person needs to
look.

| Message | What it means | What to do |
| --- | --- | --- |
| `not a facility page or an inspection report` | The file is some other page, often the list. | Delete it from the folder. |
| `cannot tell which facility this page is` | The page was saved in a way that lost its address. | Open the restaurant from the list again and save with Chrome or Edge. |
| `report for X but that facility's page is not in the folder` | A report was saved without the restaurant's own page. | Save the restaurant's page too. |
| `X has no Routine on DATE in its history` | The report does not belong to that restaurant's history as saved. | Save the restaurant's page again; the history may have changed since. |
| `is in the folder twice` | The same page was saved two times. | Delete one copy. |
| `unknown violation category`, `unknown inspection type`, or another parser message | The county has used a value this tool has not seen. | Stop. Send the file name and message to Rowan. Do not edit the page. |
| `the county now points to a different report` or `disagrees with the archived report` | The county changed a record that is already archived. | Stop. The archive is never rewritten; an editor decides what to do. |
| `the limit is 40` | More than 40 restaurants in one folder. | Split the folder. |
| `expected the columns ...` | The county's file is laid out differently this month. | Stop. Send the file to Rowan. |

## Occasional jobs

- **An editor's note on a record:** `python -m build.add note`, then rebuild.
- **A restaurant's reply:** `python -m build.add reply`, then rebuild. Confirm
  the sender by email or phone call first. No criticism of the inspector,
  nothing abusive or promotional, 200 words at most, light edits only
  (Shereen, 2026-12-15).

When pasting a reply, one empty line starts a new paragraph and two finish.
Both commands ask for each field, show what will print and write nothing
until you type yes. Commit `editorial/` afterwards.
