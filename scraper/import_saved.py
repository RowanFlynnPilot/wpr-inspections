"""Archive pages a person saved from the county portal in their own browser.

    python -m scraper.import_saved FOLDER
    python -m scraper.import_saved FOLDER --check [--county-list FILE.xlsx]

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

--check writes nothing. It reads the whole folder and lists everything still
to fix at once: pages it cannot read, reports with no facility page, and the
reports each restaurant still needs. With --county-list it also says which
places on the county's monthly list have no page in the folder yet.
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

from scraper import archive
from scraper.fetch_inspection import to_archive_record
from scraper.parse import ParseError, parse_facility, parse_inspection
from scraper.run import ARCHIVE_DIR, BackfillNotApproved, enforce_hold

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


def review_folder(folder, load_existing):
    """Everything the import would stop on, gathered instead of raised. Writes nothing."""
    files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in (".html", ".htm"))
    problems, by_source, reports = [], {}, []
    for path in files:
        html = path.read_text(encoding="utf-8", errors="replace")
        try:
            if classify(html) == "facility":
                facility = parse_facility(html)
                facility["source_id"] = facility_source_id(html)
                if facility["source_id"] in by_source:
                    problems.append(f"{path.name}: {facility['name']} is in the folder twice")
                else:
                    by_source[facility["source_id"]] = dict(facility, file=path.name)
            else:
                reports.append((path.name, parse_inspection(html)))
        except (ParseError, ImportProblem) as problem:
            problems.append(f"{path.name}: {problem}")

    saved = {source_id: {} for source_id in by_source}
    for name, parsed in reports:
        facility = by_source.get(parsed["facility_source_id"])
        key = (parsed["date"], parsed["type"])
        if facility is None:
            problems.append(f"{name}: report for {parsed['facility_name']} ({key[0]} {key[1]}) "
                            f"but that facility's page is not in the folder")
            continue
        entry = next((h for h in facility["history"] if (h["date"], h["type"]) == key), None)
        if entry is None:
            problems.append(f"{name}: {facility['name']} has no {key[1]} on {key[0]} in its history")
        elif key in saved[facility["source_id"]]:
            problems.append(f"{name}: {facility['name']} {key[0]} {key[1]} is in the folder twice")
        else:
            try:
                to_archive_record(parsed, entry, facility["source_id"])
                saved[facility["source_id"]][key] = name
            except ParseError as problem:
                problems.append(f"{name}: {problem}")

    facilities = []
    for source_id, facility in sorted(by_source.items(), key=lambda item: item[1]["name"]):
        existing = load_existing(facility["facility_id"])
        to_save, stored = [], {archive.inspection_key(i) for i in existing["inspections"]} if existing else set()
        try:
            archive.check_stored_against_history(existing, facility["history"])
            to_save = [h for h in archive.missing_history(existing, facility["history"])
                       if (h["date"], h["type"]) not in saved[source_id]]
        except archive.ArchiveConflict as problem:
            problems.append(f"{facility['file']}: {facility['name']}: {problem}")
        facilities.append({
            "name": facility["name"], "address": facility["address"],
            "facility_id": facility["facility_id"], "file": facility["file"],
            "saved": sorted(saved[source_id]), "stored": sorted(stored), "to_save": to_save,
        })
    try:
        enforce_hold(len(facilities))
    except BackfillNotApproved as problem:
        problems.append(str(problem))
    if not files:
        problems.append(f"no .html files in {folder}")
    return {"facilities": facilities, "problems": problems}


def is_ready(review):
    return not review["problems"] and not any(f["to_save"] for f in review["facilities"])


def not_in_folder(review, visits):
    """Places on the county's list with no matching facility page in the folder."""
    from scraper.county_list import places, same_place
    return [(name, line, group) for name, line, group in places(visits)
            if not any(same_place(group[0], f) for f in review["facilities"])]


def other_names(review, visits):
    """Saved pages whose street address is on the county's list under a different name.

    [(saved name, address, county's name)]. Not a stop: the county may only spell
    it differently. But a new owner at an old address is a new record, and a
    page for the earlier one must not stand in for it.
    """
    from scraper.county_list import norm, places
    found = []
    for facility in review["facilities"]:
        here = [name for name, _, group in places(visits)
                if norm(group[0]["address"]) and norm(facility["address"]).startswith(norm(group[0]["address"]))]
        if here and norm(facility["name"]) not in {norm(name) for name in here}:
            found += [(facility["name"], facility["address"], name) for name in here]
    return found


def format_review(review, visits=None):
    """Pure: the review as plain text for the person saving pages."""
    lines = []
    waiting = [f for f in review["facilities"] if f["to_save"]]
    complete = [f for f in review["facilities"] if not f["to_save"]]
    if review["problems"]:
        lines += ["Fix these first:"] + [f"  - {p}" for p in review["problems"]] + [""]
    if waiting:
        lines.append("Reports still to save:")
        for facility in waiting:
            lines.append(f"  {facility['name']}, {facility['address']}")
            lines += [f"    - {h['date']}  {h['type']}  ({h['summary']})" for h in facility["to_save"]]
        lines.append("")
    if complete:
        lines.append("Complete:")
        lines += [f"  {f['name']}, {f['address']}: {len(f['saved'])} saved, "
                  f"{len(f['stored'])} already archived" for f in complete]
        lines.append("")
    if visits is not None:
        absent = not_in_folder(review, visits)
        if absent:
            lines.append("On the county's list with no page in the folder (matched by name and "
                         "street address; check by eye, and skip places the lookup does not cover):")
            for name, line, group in absent:
                dates = ", ".join(f"{v['date']} {v['type']}" for v in group)
                lines.append(f"  - {name}, {line}: {dates}")
        else:
            lines.append("Every place on the county's list has a page in the folder.")
        lines.append("")
        renamed = other_names(review, visits)
        if renamed:
            lines.append("Same address, different name (a new owner or license is a new record: "
                         "confirm each saved page is the place the county inspected):")
            lines += [f"  - saved page: {saved}, {address}; county's list: {listed}"
                      for saved, address, listed in renamed]
            lines.append("")
    lines.append("Ready to import." if is_ready(review)
                 else "Not ready. Nothing has been written.")
    return "\n".join(lines)


def import_saved(folder, archive_dir, run_date, log=print):
    facilities, reports = read_folder(folder)
    enforce_hold(len(facilities))
    planned = plan_import(
        facilities, reports, lambda fid: archive.load_facility(archive_dir, fid), run_date)
    for facility in planned:
        archive.write_facility(archive_dir, facility)
        log(f"{facility['facility_id']}  {facility['name']}: "
            f"{len(facility['inspections'])} "
            f"{'inspection' if len(facility['inspections']) == 1 else 'inspections'} archived")
    return planned


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE_DIR)
    parser.add_argument("--check", action="store_true",
                        help="list everything still to fix; write nothing")
    parser.add_argument("--county-list", type=Path,
                        help="with --check: the county's monthly .xlsx to compare against")
    args = parser.parse_args(argv)
    if args.county_list and not args.check:
        parser.error("--county-list is only used with --check")
    if args.check:
        from scraper.county_list import CountyListProblem, read_county_list
        try:
            visits = read_county_list(args.county_list) if args.county_list else None
        except CountyListProblem as problem:
            sys.exit(f"Not read: {problem}")
        review = review_folder(args.folder, lambda fid: archive.load_facility(args.archive, fid))
        sys.stdout.reconfigure(encoding="utf-8")
        print(format_review(review, visits))
        sys.exit(0 if is_ready(review) else 1)
    try:
        import_saved(args.folder, args.archive, date.today().isoformat())
    except ImportProblem as problem:
        sys.exit(f"Not imported: {problem}")


if __name__ == "__main__":
    main()
