"""archive -> the JSON the embed reads.

    python -m build.build_public [--archive DIR] [--out DIR] [--notes FILE] [--replies FILE] [--date YYYY-MM-DD] [--demo]

Writes index.json (one row per in-scope facility, A to Z),
facility/<facility_id>.json (full history for the detail view) and meta.json.
Everything is written to a temp folder first and swapped in whole, so a
failure leaves the previous data untouched.
"""

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from build.config import (
    ALLOWED_FACILITY_TYPES, LOOKUP_COMPLETE, SMALL_MONTH, STALE_AFTER_DAYS, STREAK_THRESHOLD)
from build.notes import DEFAULT_NOTES, load_notes
from build.replies import DEFAULT_REPLIES, load_replies
from build.place import place_of
from build.status import facility_status
from scraper.archive import load_all
from scraper.fetch_inspection import inspection_url

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARCHIVE = ROOT / "archive" / "facilities"
DEFAULT_OUT = ROOT / "web" / "public" / "data"


class NothingToPublish(Exception):
    """The archive holds no in-scope facility. An empty lookup is never published."""


def in_scope(facility):
    return facility["type"] in ALLOWED_FACILITY_TYPES


def index_row(facility):
    return {
        "id": facility["facility_id"],
        "name": facility["name"],
        "address": facility["address"],
        "place": place_of(facility["address"]),
        "status": facility_status(facility),
    }


def build_index(archived):
    """Pure: in-scope rows in alphabetical order. No other order exists."""
    rows = [index_row(f) for f in archived.values() if in_scope(f)]
    return sorted(rows, key=lambda r: (r["name"].casefold(), r["id"]))


def build_detail(facility, demo=False, notes=(), replies=()):
    """Pure: one facility's detail file. History stays within this Facility ID."""
    inspections = sorted(facility["inspections"],
                         key=lambda i: (i["date"], i["type"]), reverse=True)
    return {
        "id": facility["facility_id"],
        "name": facility["name"],
        "address": facility["address"],
        "type": facility["type"],
        "license_status": facility["status"],
        "status": facility_status(facility),
        "notes": list(notes),
        "replies": list(replies),
        "inspections": [{
            "date": i["date"],
            "type": i["type"],
            "complexity": i["complexity"],
            "reinspection_required": i["reinspection_required"],
            "report_url": None if demo else inspection_url(facility["source_id"], i["source_id"]),
            "violations": i["violations"],
            "corrected_violations": i["corrected_violations"],
        } for i in inspections],
    }


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")


def build(archive_dir, out_dir, updated, demo=False, notes_path=DEFAULT_NOTES,
          replies_path=DEFAULT_REPLIES, small_month=None):
    archived = load_all(archive_dir)
    notes = load_notes(notes_path, set(archived))
    replies = load_replies(replies_path, archived)
    index = build_index(archived)
    if not index:
        raise NothingToPublish(f"no in-scope facility in {archive_dir}")

    out_dir = Path(out_dir)
    staging = out_dir.with_name(out_dir.name + ".staging")
    if staging.exists():
        shutil.rmtree(staging)
    write_json(staging / "index.json", {"facilities": index})
    for row in index:
        write_json(staging / "facility" / f"{row['id']}.json",
                   build_detail(archived[row["id"]], demo, notes.get(row["id"], ()),
                                replies.get(row["id"], ())))
    write_json(staging / "meta.json", {
        "updated": updated,
        "demo": demo,
        "facility_count": len(index),
        "complete": LOOKUP_COMPLETE,
        "earliest_inspection": min(
            (i["date"] for row in index for i in archived[row["id"]]["inspections"]), default=None),
        # The nine-facility test data has only small months, so it shows percentages;
        # a demo the size of a launch asks for the real rule with --small-month.
        "small_month": small_month if small_month is not None else (0 if demo else SMALL_MONTH),
        # The day a record was last added to an in-scope facility: ours, not the county's.
        "last_added": max(
            (i["archived_on"] for row in index for i in archived[row["id"]]["inspections"]
             if i.get("archived_on")), default=None),
        "stale_after_days": 0 if demo else STALE_AFTER_DAYS,
        "streak_threshold": STREAK_THRESHOLD,
    })
    # Monthly summaries live beside the public data; carry them across the swap.
    if (out_dir / "month").exists():
        shutil.copytree(out_dir / "month", staging / "month")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    staging.rename(out_dir)
    return len(index)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--date", default=date.today().isoformat(),
                        help="'last updated' date shown in the embed footer")
    parser.add_argument("--notes", type=Path, default=DEFAULT_NOTES,
                        help="editor's notes file (see build/notes.py)")
    parser.add_argument("--replies", type=Path, default=DEFAULT_REPLIES,
                        help="replies from restaurants (see build/replies.py)")
    parser.add_argument("--demo", action="store_true",
                        help="mark the output as invented demonstration data")
    parser.add_argument("--small-month", type=int, default=None,
                        help="override the small-month minimum (demo builds default to 0, off)")
    args = parser.parse_args(argv)
    count = build(args.archive, args.out, args.date, args.demo, args.notes, args.replies,
                  args.small_month)
    print(f"wrote {count} facilities to {args.out}")


if __name__ == "__main__":
    sys.exit(main())
