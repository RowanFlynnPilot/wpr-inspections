"""archive -> monthly summary JSON the monthly story is written from.

    python -m build.build_month YYYY-MM [--archive DIR] [--out DIR]
    python -m build.build_month --previous     (the month before today's)
    python -m build.build_month --all          (every month in the archive)

Writes <out>/month/<YYYY-MM>.json. Only two lists name a facility:
`persistent` and `streaks`. Nothing else is named, counted per facility or
ordered by violations.
"""

import argparse
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from build.build_public import DEFAULT_ARCHIVE, DEFAULT_OUT, in_scope, write_json
from build.config import STREAK_THRESHOLD
from build.status import clean_streak, has_repeat_priority, of_category
from scraper.archive import load_all


def previous_month(today):
    year, month = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    return f"{year:04d}-{month:02d}"


def months_in(archived):
    """Every YYYY-MM with at least one in-scope inspection, oldest first."""
    return sorted({i["date"][:7] for f in archived.values() if in_scope(f)
                   for i in f["inspections"]})


def named(facility, inspection, **extra):
    return {"facility_id": facility["facility_id"], "name": facility["name"],
            "address": facility["address"], "date": inspection["date"],
            "type": inspection["type"], **extra}


def build_month(archived, month):
    """Pure: the summary dict for one YYYY-MM."""
    pairs = sorted(
        ((f, i) for f in archived.values() if in_scope(f)
         for i in f["inspections"] if i["date"].startswith(month)),
        key=lambda p: (p[0]["name"].casefold(), p[1]["date"], p[1]["type"]))

    codes = Counter()
    titles = {}
    persistent = []
    streaks = []
    without_priority = 0
    for facility, inspection in pairs:
        priority = of_category(inspection, "Priority")
        if not priority:
            without_priority += 1
        for violation in priority:
            codes[violation["code"]] += 1
            titles.setdefault(violation["code"], violation["title"])

        if has_repeat_priority(inspection):
            persistent.append(named(facility, inspection,
                                    reason="Priority item marked REPEAT by the inspector"))
        elif inspection["type"] == "Follow Up" and priority:
            persistent.append(named(facility, inspection,
                                    reason="Priority item observed at a follow-up inspection"))

        if (inspection["type"] == "Routine"
                and clean_streak(facility, as_of=inspection["date"]) == STREAK_THRESHOLD):
            streaks.append(named(facility, inspection, clean_streak=STREAK_THRESHOLD))

    total = len(pairs)
    return {
        "month": month,
        "inspections": total,
        "inspections_by_type": dict(sorted(Counter(i["type"] for _, i in pairs).items())),
        "no_priority_count": without_priority,
        "no_priority_share": round(without_priority / total, 3) if total else None,
        "priority_codes": [
            {"code": code, "title": titles[code], "count": count}
            for code, count in sorted(codes.items(), key=lambda c: (-c[1], c[0]))
        ],
        "persistent": persistent,
        "streaks": streaks,
        "streak_threshold": STREAK_THRESHOLD,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("month", nargs="?", help="YYYY-MM")
    parser.add_argument("--previous", action="store_true")
    parser.add_argument("--all", action="store_true",
                        help="every month that has an in-scope inspection")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if sum([bool(args.month), args.previous, args.all]) != 1:
        parser.error("give exactly one of: a month, --previous, --all")

    archived = load_all(args.archive)
    if args.all:
        months = months_in(archived)
    else:
        months = [previous_month(date.today()) if args.previous else args.month]
    trend = []
    for month in months:
        date.fromisoformat(month + "-01")  # raises on a malformed month
        summary = build_month(archived, month)
        path = args.out / "month" / f"{month}.json"
        write_json(path, summary)
        print(f"wrote {path} ({summary['inspections']} inspections)")
        trend.append({"month": month, "inspections": summary["inspections"],
                      "no_priority_share": summary["no_priority_share"]})
    if args.all:
        # The embed's "at a glance" panel reads this: which months exist, and
        # the countywide share for each, for its month-by-month chart.
        write_json(args.out / "month" / "index.json", {"months": months, "trend": trend})


if __name__ == "__main__":
    sys.exit(main())
