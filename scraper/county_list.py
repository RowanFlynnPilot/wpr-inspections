"""The county's monthly list of inspections -> a checklist of pages to save.

    python -m scraper.county_list FILE.xlsx [--archive DIR] [-o FILE]

The Health Department answers WPR's monthly records request with one .xlsx:
one row per visit, giving the place, its address, the visit type and the
date. It holds no findings, so it cannot feed the archive. It does say which
places to open on the portal that month.

This prints that list as a checklist, A to Z by place, and marks a visit the
archive already holds. A place is matched to the archive by name and street
address only to save the reader a trip; nothing is archived from this file
and the match decides nothing. The import still checks every page.
"""

import argparse
import re
import sys
from datetime import date, datetime
from pathlib import Path

from scraper.archive import load_all
from scraper.config import SAMPLE_LIMIT
from scraper.run import ARCHIVE_DIR

COLUMNS = ("Name", "FacilityAddress1", "FacilityCity1", "FacilityZipCode",
           "InspectionType1", "InspectionDate1")
PORTAL_LIST = ("https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/"
               "module_facilities.xsp?module=Food")


class CountyListProblem(Exception):
    """The file is not the list this expects. The message says what differs."""


def _text(value):
    return "" if value is None else str(value).strip()


def _day(value, row):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    for pattern in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(_text(value), pattern).date().isoformat()
        except ValueError:
            pass
    raise CountyListProblem(f"row {row}: cannot read the inspection date {value!r}")


def read_county_list(path):
    """Every visit in the file, in file order. Raises if the columns differ."""
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    if len(book.sheetnames) != 1:
        raise CountyListProblem(f"expected one sheet, found {len(book.sheetnames)}")
    rows = book[book.sheetnames[0]].iter_rows(values_only=True)
    header = tuple(_text(cell) for cell in next(rows, ()))
    if header[:len(COLUMNS)] != COLUMNS or any(header[len(COLUMNS):]):
        raise CountyListProblem(
            f"expected the columns {', '.join(COLUMNS)}; found {', '.join(h for h in header if h)}")
    visits = []
    for number, row in enumerate(rows, start=2):
        cells = [_text(cell) for cell in row[:len(COLUMNS)]]
        if not any(cells):
            continue
        name, address, city, zip_code, kind, _ = cells
        if not name or not kind:
            raise CountyListProblem(f"row {number}: a name or visit type is blank")
        visits.append({"name": name, "address": address, "city": city, "zip": zip_code,
                       "type": kind, "date": _day(row[5], number)})
    if not visits:
        raise CountyListProblem("the file lists no visits")
    return visits


def norm(text):
    return re.sub(r"[^A-Z0-9]+", " ", text.upper()).strip()


def same_place(visit, facility):
    """Same name and same street address, ignoring case and punctuation."""
    street = norm(visit["address"])
    return (norm(visit["name"]) == norm(facility["name"])
            and bool(street) and norm(facility["address"]).startswith(street))


def places(visits):
    """Visits grouped by place, A to Z: [(name, address line, [visits by date])]."""
    grouped = {}
    for visit in visits:
        line = ", ".join(part for part in (visit["address"], visit["city"]) if part)
        grouped.setdefault((norm(visit["name"]), norm(line)), (visit["name"], line, []))[2].append(visit)
    return [(name, line, sorted(group, key=lambda v: v["date"]))
            for _, (name, line, group) in sorted(grouped.items())]


def checklist(visits, archived, title="the county's list"):
    """Pure: Markdown checklist for one county file. `archived` is {facility_id: facility}."""
    listed = places(visits)
    lines = [f"# Pages to save from the county portal: {title}", "",
             f"{len(visits)} visits at {len(listed)} places, A to Z. The order means nothing.", "",
             "For each place: find it on the portal's food list, save its page, then open",
             "and save every inspection in its history that the archive does not hold yet.",
             "The import names any report still missing.", "",
             f"Portal: {PORTAL_LIST}", "",
             "The county's file also lists places this lookup does not cover, such as",
             "convenience stores, groceries and hotels. A place that is not on the portal's",
             "food list of facilities serving meals can be crossed off.", ""]
    if len(listed) > SAMPLE_LIMIT:
        lines += [f"**This list has {len(listed)} places. The import takes at most "
                  f"{SAMPLE_LIMIT} facility pages at a time while the hold is on.**", ""]
    for name, line, group in listed:
        matches = [f for f in archived.values() if same_place(group[0], f)]
        known = f" (archived as {', '.join(sorted(f['facility_id'] for f in matches))})" if matches else ""
        lines.append(f"## {name}")
        lines.append(f"{line}{known}")
        lines.append("")
        stored = {i["date"] for f in matches for i in f["inspections"]}
        for visit in group:
            done = visit["date"] in stored
            mark = "x" if done else " "
            note = " (an inspection on this date is already archived)" if done else ""
            lines.append(f"- [{mark}] {visit['date']}  {visit['type']}{note}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("file", type=Path, help="the county's .xlsx")
    parser.add_argument("--archive", type=Path, default=ARCHIVE_DIR)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args(argv)
    try:
        text = checklist(read_county_list(args.file), load_all(args.archive), args.file.stem)
    except CountyListProblem as problem:
        sys.exit(f"Not read: {problem}")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {args.output}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
