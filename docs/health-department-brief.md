# Draft brief for the Marathon County Health Department

**Status: draft for Shereen. Not sent to anyone.** Written 2026-11-30 from
what the code does today. Numbers marked "estimate" come from one day's look
at the portal and should be treated that way.

## What Wausau Pilot & Review is building

A public lookup of restaurant inspection results, drawn from the reports the
Health Department already posts at
https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/module_facilities.xsp?module=Food.

A working demonstration with invented restaurants is at
https://rowanflynnpilot.github.io/wpr-inspections/.

## Why we stopped publishing inspections, and what is different now

WPR stopped running inspection results in June 2025. A flat list of
violations treated a cracked floor tile the same as skipped handwashing, and
that was not fair to the restaurants or useful to readers.

The new tool is built around the county's own judgments:

- Every item carries the county's category: priority, priority foundation or
  core. Core items are collapsed under "Facilities and maintenance".
- "Repeat" and "corrected during inspection" appear only where the inspector
  recorded them.
- There is no score, grade, ranking or "worst" list, and no way to sort
  restaurants by violations. The list is alphabetical.
- Every status shows the date of the inspection it describes, with the line:
  "An inspection records one visit on one day. Conditions can be better or
  worse on any other day."
- Every visit links back to the county's own report.
- A change of license starts a new record. History is never carried over to
  a new owner.
- Owners are told on every record how to reach the editor.

## What we are asking

1. **Is there a preferred way to get these records?** An export, a feed, or a
   periodic file would be better for everyone than reading the public pages.
2. **If not, may we read the public portal automatically, on these terms?**
   - It identifies itself on every request as
     `WausauPilotAndReview-InspectionsArchive/1.0 (Wausau Pilot & Review; editor@wausaupilotandreview.com)`.
   - One request at a time, with a three-second pause before each.
   - Once a week, at an hour you choose.
   - It reads only the "Retail Food - Serving Meals" module: the facility
     list, facility pages, and inspection reports. It does not read
     temperature logs or images, and it does not log in to anything.
   - It stops at once on any refusal and does not retry.
3. **Would the department like to see the lookup before it is public,** and
   is there someone who can tell us if a description of a rule or of the
   inspection process is wrong?

## What that reading amounts to

| | Requests | How long |
| --- | --- | --- |
| First full pass, once | About 2,600 (estimate): 12 list pages, 563 facility pages, roughly 2,000 reports | About 3 hours |
| Each week after | 12 list pages, plus one page for each facility with a new inspection, plus each new report. Likely under 200. (estimate) | Minutes |

The portal's bot protection currently refuses the reader. Allowing it would
mean a rule for the User-Agent string above, or for an address we agree on.

## What happened on 2026-11-30

In the spirit of saying so first: while building the tool we loaded about
ten pages of the portal with an automated browser to learn its layout. The
portal's bot check stopped it. We did not try to get past the check and have
made no automated requests since, apart from one that confirmed the reader
is refused. Three pages from that day (the first list page, one facility,
one report) are kept as test files.

## Two things we would value a correction on

The lookup explains terms in plain language. These lines are ours, not the
county's, and we would rather be corrected now than later:

- "Pre-inspection: an inspection before a license is issued, such as for a
  new restaurant or a new owner."
- "Simple, moderate or complex describes how much food preparation a kitchen
  does. It is part of the license, not a judgment of how the restaurant did."

All such wording is collected in one file, `COPY_REVIEW.md`, which we can send.

## Contact

Wausau Pilot & Review, PO Box 117, Wausau, WI 54402 · 715-301-5539 ·
editor@wausaupilotandreview.com
