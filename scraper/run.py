"""Orchestrate one scraper run.

    python -m scraper.run --pick-sample 40 --sample-file sample.json
        Walk the list only and write a spread of facilities to sample.json.

    python -m scraper.run --sample-file sample.json
        Archive just the facilities named in sample.json.

    python -m scraper.run
        Archive everything new on the list. Refused until
        config.FULL_BACKFILL_APPROVED is True.

Any raise stops the run. Facility files already written by this run are
complete and correct on their own; the workflow does not commit a failed run.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from scraper import archive
from scraper.client import Portal
from scraper.config import FULL_BACKFILL_APPROVED, SAMPLE_LIMIT
from scraper.fetch_facility import fetch_facility
from scraper.fetch_inspection import fetch_inspection
from scraper.list_facilities import list_facilities

ARCHIVE_DIR = Path(__file__).resolve().parent.parent / "archive" / "facilities"


class BackfillNotApproved(Exception):
    """A run asked for more facilities than the publisher's hold allows."""


def latest_archived(facility):
    """Date of the newest archived inspection, or None."""
    return max((i["date"] for i in facility["inspections"]), default=None)


def rows_to_fetch(rows, archived):
    """Pure: list rows that are new or whose last-inspection date has moved."""
    by_source = {f["source_id"]: f for f in archived.values()}
    wanted = []
    for row in rows:
        known = by_source.get(row["source_id"])
        if known is None or latest_archived(known) != row["last_inspection"]:
            wanted.append(row)
    return wanted


def pick_sample(rows, size):
    """Pure: an even spread across the list, each facility type represented.

    Only facilities with a last-inspection date are picked, in proportion to
    their type's share of the list, at least one per type.
    """
    dated = [r for r in rows if r["last_inspection"]]
    by_type = {}
    for row in dated:
        by_type.setdefault(row["type"], []).append(row)
    if size < len(by_type):
        raise ValueError(f"sample of {size} cannot cover {len(by_type)} facility types")

    quota = {t: max(1, round(size * len(group) / len(dated))) for t, group in by_type.items()}
    largest = max(by_type, key=lambda t: len(by_type[t]))
    quota[largest] += size - sum(quota.values())

    picked = []
    for ftype, group in sorted(by_type.items()):
        count = min(quota[ftype], len(group))
        step = len(group) / count
        picked.extend(group[int(i * step)] for i in range(count))
    return picked


def enforce_hold(count):
    if count > SAMPLE_LIMIT and not FULL_BACKFILL_APPROVED:
        raise BackfillNotApproved(
            f"this run would fetch {count} facilities; the limit is {SAMPLE_LIMIT} "
            f"until FULL_BACKFILL_APPROVED is set in scraper/config.py")


def archive_facility(portal, row, archive_dir, run_date, log):
    """Fetch one facility and every report not yet archived, then write its file."""
    facility = fetch_facility(portal, row["source_id"])
    existing = archive.load_facility(archive_dir, facility["facility_id"])
    archive.check_stored_against_history(existing, facility["history"])
    todo = archive.missing_history(existing, facility["history"])
    log(f"{facility['facility_id']}  {facility['name']}: "
        f"{len(todo)} new of {len(facility['history'])} listed")
    new = [fetch_inspection(portal, row["source_id"], entry) for entry in todo]
    archive.write_facility(
        archive_dir, archive.merge_facility(existing, facility, new, run_date))


def run(archive_dir, sample_ids, run_date, log=print):
    archived = archive.load_all(archive_dir)
    with Portal() as portal:
        rows = list_facilities(portal)
        log(f"list: {len(rows)} facilities")
        on_list = {r["source_id"] for r in rows}

        if sample_ids is not None:
            unknown = set(sample_ids) - on_list
            if unknown:
                raise ValueError(f"sample names facilities not on the list: {sorted(unknown)}")
            rows = [r for r in rows if r["source_id"] in set(sample_ids)]

        wanted = rows_to_fetch(rows, archived)
        enforce_hold(len(wanted))
        log(f"to fetch: {len(wanted)}")
        for row in wanted:
            archive_facility(portal, row, archive_dir, run_date, log)

    fetched = {r["source_id"] for r in wanted}
    for facility in archived.values():
        if facility["source_id"] in on_list and facility["source_id"] not in fetched:
            archive.write_facility(archive_dir, archive.touch_last_seen(facility, run_date))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sample-file", type=Path)
    parser.add_argument("--pick-sample", type=int, metavar="N")
    args = parser.parse_args(argv)

    if args.pick_sample:
        if not args.sample_file:
            parser.error("--pick-sample needs --sample-file to write to")
        enforce_hold(args.pick_sample)
        with Portal() as portal:
            rows = list_facilities(portal)
        sample = pick_sample(rows, args.pick_sample)
        args.sample_file.write_text(json.dumps(sample, indent=2) + "\n", encoding="utf-8")
        print(f"list: {len(rows)} facilities; wrote {len(sample)} to {args.sample_file}")
        return

    sample_ids = None
    if args.sample_file:
        sample_ids = [r["source_id"] for r in json.loads(args.sample_file.read_text("utf-8"))]
        enforce_hold(len(sample_ids))
    run(ARCHIVE_DIR, sample_ids, date.today().isoformat())


if __name__ == "__main__":
    sys.exit(main())
