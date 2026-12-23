"""Monthly summary -> plain reporting notes for the monthly story.

    python -m build.story_notes YYYY-MM [--archive DIR] [--replies FILE] [-o FILE]

Prints Markdown notes built from the same summary build_month writes: the
month's totals, the most-cited Priority sections, and the two lists allowed
to name a restaurant. It is a fact sheet, not a draft. It adds no adjectives,
no ranking and no restaurant that the summary does not already name.

Where a restaurant named here has sent a reply that is printed on its record,
the note says so and which inspection the reply answers, so the reporter
reads it before writing. The reply's text is not repeated here.
"""

import argparse
import sys
from pathlib import Path

from build.build_month import build_month, previous_month
from build.build_public import DEFAULT_ARCHIVE, DEFAULT_REPLIES
from build.config import SMALL_MONTH
from build.replies import load_replies
from scraper.archive import load_all

AP_MONTHS = ["Jan.", "Feb.", "March", "April", "May", "June",
             "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
FULL_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]


def ap_date(iso):
    year, month, day = (int(part) for part in iso.split("-"))
    return f"{AP_MONTHS[month - 1]} {day}, {year}"


def month_name(month):
    year, number = month.split("-")
    return f"{FULL_MONTHS[int(number) - 1]} {year}"


def percent(share):
    return f"{round(share * 100)}%"


def totals_line(summary):
    if not summary["inspections"]:
        return "No in-scope inspections are archived for this month."
    kinds = ", ".join(f"{count} {kind.lower()}"
                      for kind, count in summary["inspections_by_type"].items())
    return (f"{summary['inspections']} inspections ({kinds}). "
            f"{summary['no_priority_count']} of {summary['inspections']} "
            f"({percent(summary['no_priority_share'])}) recorded no priority violation.")


def reply_note(replies, facility_id):
    """A sentence for a named restaurant that has a reply on its record, else ''."""
    sent = (replies or {}).get(facility_id)
    if not sent:
        return ""
    about = sorted({r["about"] for r in sent})
    which = ", ".join(ap_date(day) for day in about)
    plural = "inspections" if len(about) > 1 else "inspection"
    return (f" The restaurant has replied about its {which} {plural}; "
            f"the reply is printed on its record. Read it before writing.")


def story_notes(summary, previous=None, replies=None):
    """Pure: Markdown notes for one month. `previous` is the month before, if built.

    `replies` is the checked replies by Facility ID. Only restaurants the
    summary already names are looked up in it.
    """
    lines = [f"# Restaurant inspections, {month_name(summary['month'])}: reporting notes", ""]
    lines += ["Built from the archive. Check each named record against the county's "
              "report before publishing.", ""]

    lines += ["## The month", "", f"- {totals_line(summary)}"]
    if 0 < summary["inspections"] < SMALL_MONTH:
        lines.append(f"- Only {summary['inspections']} inspections are archived for this month. "
                     f"Use the counts, not the percentage: a share of so few says little "
                     f"about the county.")
    if previous and previous["inspections"]:
        lines.append(f"- {month_name(previous['month'])}, for comparison: {totals_line(previous)}")
    lines.append("")

    lines += ["## Most-cited priority sections", ""]
    if summary["priority_codes"]:
        lines += ["Counts are citations across all inspections this month. "
                  "No restaurant is attached to these.", "",
                  "| Food code section | County title | Times cited |", "| --- | --- | --- |"]
        lines += [f"| {c['code']} | {c['title']} | {c['count']} |"
                  for c in summary["priority_codes"]]
    else:
        lines.append("No priority violations were recorded this month.")
    lines.append("")

    lines += ["## Persistent problems (may be named)", ""]
    if summary["persistent"]:
        lines += [f"- **{p['name']}**, {p['address']}. {p['type']} inspection "
                  f"{ap_date(p['date'])}. {p['reason']}.{reply_note(replies, p['facility_id'])}"
                  for p in summary["persistent"]]
    else:
        lines.append("None this month.")
    lines.append("")

    threshold = summary["streak_threshold"]
    lines += [f"## Reached {threshold} routine inspections in a row with no priority "
              f"violation (may be named)", ""]
    if summary["streaks"]:
        lines += [f"- **{s['name']}**, {s['address']}. Routine inspection {ap_date(s['date'])}."
                  f"{reply_note(replies, s['facility_id'])}"
                  for s in summary["streaks"]]
    else:
        lines.append("None this month.")
    lines.append("")

    lines += [
        "## Before this runs", "",
        "- Severity, repeat and corrected-on-site labels are the county's. Quote them; do not reclassify.",
        "- No score, grade, rank or \"worst\" list. A violation count does not lead the headline or a record.",
        "- Every status carries its inspection date.",
        "- Lists above are alphabetical. Their order means nothing.",
        "- An inspection is one visit on one day.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("month", help="YYYY-MM")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--replies", type=Path, default=DEFAULT_REPLIES)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args(argv)

    from datetime import date
    first = date.fromisoformat(args.month + "-01")
    archived = load_all(args.archive)
    notes = story_notes(build_month(archived, args.month),
                        build_month(archived, previous_month(first)),
                        load_replies(args.replies, archived))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(notes, encoding="utf-8", newline="\n")
        print(f"wrote {args.output}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(notes)


if __name__ == "__main__":
    main()
