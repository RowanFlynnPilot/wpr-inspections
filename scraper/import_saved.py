"""Archive pages a person saved from the county portal in their own browser.

    python -m scraper.import_saved FOLDER

FOLDER holds .html files saved by hand ("Save page as"): any number of
facility pages, and for each one the inspection reports in its history. File
names do not matter; each page is recognised by its content.

This goes through the same parsers, cross-checks and append-only archive
writer as a scraper run. It makes no network requests. Nothing is written
unless every page in the folder passes:

- every report must belong to a facility page in the folder;
- every report must match a line in that facility's inspection history;
- every history line not yet archived must have its report in the folder
  (a half-archived history would make streaks and status wrong).
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

from scraper import archive
from scraper.fetch_inspection import to_archive_record
from scraper.parse import ParseError, parse_facility, parse_inspection
from scraper.run import ARCHIVE_DIR, enforce_hold

_FACILITY_URL = re.compile(r"formFacility\.xsp\?id=([0-9A-Fa-f]{32})")
_SAVED_FROM = re.compile(r"<!--\s*saved from url=\(\d+\)(\S+)\s*-->")
_FACUNID = re.compile(r'var facunid = "([0-9A-Fa-f]{32})"')


class ImportProblem(Exception):
    """The folder cannot be archived as it stands. The message says what to fix."""


def classify(html):
    """'facility', 'inspection', or raise for anything else."""
    if 'documentIdCF1"' in html:
        return "facility"
    if 'inspTypeCF1"' in html:
        return "inspection"
    raise ImportProblem("not a facility page or an inspection report")


def facility_source_id(html):
    """The portal's id for a saved facility page, from the page itself."""
    saved_from = _SAVED_FROM.search(html)
    if saved_from:
        in_url = _FACILITY_URL.search(saved_from.group(1))
        if in_url:
            return in_url.group(1).upper()
    in_script = set(m.upper() for m in _FACUNID.findall(html))
    if len(in_script) == 1:
        return in_script.pop()
    raise ImportProblem(
        "cannot tell which facility this page is. Save it again from its own "
        "address (formFacility.xsp?id=...) with Chrome or Edge")


def read_folder(folder):
    """Parse every saved page. Returns (facilities, reports), each with its file name."""
    files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in (".html", ".htm"))
    if not files:
        raise ImportProblem(f"no .html files in {folder}")
    facilities, reports = [], []
    for path in files:
        html = path.read_text(encoding="utf-8", errors="replace")
        try:
            if classify(html) == "facility":
                facility = parse_facility(html)
                facility["source_id"] = facility_source_id(html)
                facilities.append((path.name, facility))
            else:
                reports.append((path.name, parse_inspection(html)))
        except (ParseError, ImportProblem) as problem:
            raise type(problem)(f"{path.name}: {problem}") from None
    return facilities, reports


def plan_import(facilities, reports, load_existing, run_date):
    """Pure given load_existing: the facility files to write. Raises on any gap."""
    by_source = {}
    for name, facility in facilities:
        if facility["source_id"] in by_source:
            raise ImportProblem(f"{name}: {facility['name']} is in the folder twice")
        by_source[facility["source_id"]] = facility

    records = {source_id: {} for source_id in by_source}
    for name, parsed in reports:
        facility = by_source.get(parsed["facility_source_id"])
        if facility is None:
            raise ImportProblem(
                f"{name}: report for {parsed['facility_name']} but that facility's "
                f"page is not in the folder")
        key = (parsed["date"], parsed["type"])
        entry = next((h for h in facility["history"] if (h["date"], h["type"]) == key), None)
        if entry is None:
            raise ImportProblem(
                f"{name}: {facility['name']} has no {key[1]} on {key[0]} in its history")
        if key in records[facility["source_id"]]:
            raise ImportProblem(f"{name}: {facility['name']} {key[0]} {key[1]} is in the folder twice")
        try:
            records[facility["source_id"]][key] = to_archive_record(
                parsed, entry, facility["source_id"])
        except ParseError as problem:
            raise ParseError(f"{name}: {problem}") from None

    planned = []
    for source_id, facility in by_source.items():
        existing = load_existing(facility["facility_id"])
        archive.check_stored_against_history(existing, facility["history"])
        missing = [h for h in archive.missing_history(existing, facility["history"])
                   if (h["date"], h["type"]) not in records[source_id]]
        if missing:
            wanted = ", ".join(f"{h['date']} {h['type']}" for h in missing)
            raise ImportProblem(
                f"{facility['name']}: save these reports too, then run again: {wanted}")
        planned.append(archive.merge_facility(
            existing, facility, list(records[source_id].values()), run_date))
    return planned


def import_saved(folder, archive_dir, run_date, log=print):
    facilities, reports = read_folder(folder)
    enforce_hold(len(facilities))
    planned = plan_import(
        facilities, reports, lambda fid: archive.load_facility(archive_dir, fid), run_date)
    for facility in planned:
        archive.write_facility(archive_dir, facility)
        log(f"{facility['facility_id']}  {facility['name']}: "
            f"{len(facility['inspections'])} inspections archived")
    return planned


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE_DIR)
    args = parser.parse_args(argv)
    try:
        import_saved(args.folder, args.archive, date.today().isoformat())
    except ImportProblem as problem:
        sys.exit(f"Not imported: {problem}")


if __name__ == "__main__":
    main()
