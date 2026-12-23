"""What is new in the archive: a digest for the newsroom, not for publication.

    python -m build.digest                      (records added by the latest run)
    python -m build.digest --since 2026-12-01   (records added on or after a date)
    python -m build.digest -o digest.md

Lists every inspection first archived in the window, A to Z by restaurant,
with the county's own style of summary line. It covers every facility type,
including those not in the public lookup, and says which are which. Flags
are the county's labels only. Nothing is ranked.
"""

import argparse
import sys
from pathlib import Path

from build.build_public import DEFAULT_ARCHIVE, in_scope
from build.status import has_repeat_priority, of_category
from build.story_notes import ap_date
from scraper.archive import load_all
from scraper.parse import count_violations


def county_summary(inspection):
    """The line the county's own history list would show: '1 priority, 2 core, 1 repeat'."""
    counts = count_violations(inspection["violations"])
    labels = [("priority", "priority"), ("priority_foundation", "priority foundation"),
              ("core", "core"), ("repeat", "repeat")]
    parts = [f"{counts[key]} {label}" for key, label in labels if counts[key]]
    return ", ".join(parts) or "No items found"


def flags(inspection):
    """County labels a reporter would want to see at a glance."""
    found = []
    if has_repeat_priority(inspection):
        found.append("priority item marked REPEAT")
    if inspection["reinspection_required"]:
        found.append("re-inspection required")
    if inspection["type"] == "Follow Up" and of_category(inspection, "Priority"):
        found.append("priority item observed at follow-up")
    return found


def latest_run(archived):
    dates = [i["archived_on"] for f in archived.values() for i in f["inspections"]
             if i.get("archived_on")]
    return max(dates, default=None)


def new_records(archived, since):
    """(facility, inspection) pairs first archived on or after `since`, A to Z."""
    pairs = [(f, i) for f in archived.values() for i in f["inspections"]
             if i.get("archived_on") and i["archived_on"] >= since]
    return sorted(pairs, key=lambda p: (p[0]["name"].casefold(), p[1]["date"], p[1]["type"]))


def digest(archived, since):
    """Pure: Markdown digest of what entered the archive on or after `since`."""
    pairs = new_records(archived, since)
    lines = [f"# New inspection records since {ap_date(since)}", ""]
    if not pairs:
        return "\n".join(lines + ["Nothing new was archived.", ""])
    facilities = {f["facility_id"] for f, _ in pairs}
    lines += [f"{len(pairs)} {'inspection' if len(pairs) == 1 else 'inspections'} at "
              f"{len(facilities)} {'facility' if len(facilities) == 1 else 'facilities'}. "
              "Listed A to Z; the order means nothing. "
              "Check any record against the county's report before naming it.", ""]
    for facility, inspection in pairs:
        scope = "" if in_scope(facility) else f" _(not in the public lookup: {facility['type']})_"
        line = (f"- **{facility['name']}**, {facility['address']}{scope}. "
                f"{inspection['type']} {ap_date(inspection['date'])}: {county_summary(inspection)}.")
        noted = flags(inspection)
        if noted:
            line += " County labels: " + "; ".join(noted) + "."
        lines.append(line)
    return "\n".join(lines + [""])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--since", help="YYYY-MM-DD; default is the latest run in the archive")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args(argv)

    archived = load_all(args.archive)
    since = args.since or latest_run(archived)
    if since is None:
        sys.exit("The archive has no dated records yet.")
    text = digest(archived, since)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {args.output}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
