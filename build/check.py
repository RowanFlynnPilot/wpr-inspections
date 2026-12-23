"""Preflight: look over the archive before publishing from it.

    python -m build.check [--archive DIR]

Prints what the archive holds and anything a person should look at before
the lookup goes out: facility types and whether each is published, values
the build has not seen before, food code sections that have no reader note,
and records that will read oddly. It changes nothing and names no "worst".

Exit code 1 if anything under "Must fix" is found, so it can gate a deploy.
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from build.build_public import DEFAULT_ARCHIVE, in_scope
from build.config import ALLOWED_FACILITY_TYPES
from build.place import place_of
from build.status import facility_status
from scraper.archive import load_all
from scraper.config import KNOWN_CATEGORIES, KNOWN_INSPECTION_TYPES

GLOSSARY = Path(__file__).resolve().parent.parent / "web" / "src" / "glossary.js"
KNOWN_COMPLEXITY = ("Simple", "Moderate", "Complex")


def glossary_sections(path=GLOSSARY):
    """Section numbers that have a reader note, read from the embed's glossary."""
    return set(re.findall(r"^\s*'(\d+-\d+\.\d+)':", path.read_text(encoding="utf-8"), re.M))


def section_of(code):
    match = re.match(r"\d+-\d+\.\d+", code.strip())
    return match.group(0) if match else None


def check(archived, noted_sections):
    """Pure: {"facts": [...], "look": [...], "must_fix": [...]} as lines of text."""
    facts, look, must_fix = [], [], []
    facilities = list(archived.values())
    inspections = [(f, i) for f in facilities for i in f["inspections"]]
    public = [f for f in facilities if in_scope(f)]

    def count(number, one, many):
        return f"{number} {one if number == 1 else many}"
    facts.append(f"{count(len(facilities), 'facility', 'facilities')}, "
                 f"{count(len(inspections), 'inspection', 'inspections')} archived.")
    facts.append(f"{count(len(public), 'facility', 'facilities')} will be in the public lookup.")
    if inspections:
        dates = sorted(i["date"] for _, i in inspections)
        facts.append(f"Inspections run from {dates[0]} to {dates[-1]}.")

    for ftype, count in sorted(Counter(f["type"] for f in facilities).items()):
        shown = "published" if ftype in ALLOWED_FACILITY_TYPES else "archived only"
        facts.append(f"Type: {ftype}: {count} ({shown}).")
    for allowed in ALLOWED_FACILITY_TYPES:
        if not any(f["type"] == allowed for f in facilities):
            look.append(f"The allow-list names {allowed!r} but no archived facility has that type.")

    for kind, count in sorted(Counter(i["type"] for _, i in inspections).items()):
        facts.append(f"Inspection type: {kind}: {count}.")
        if kind not in KNOWN_INSPECTION_TYPES:
            must_fix.append(f"Inspection type {kind!r} is not in the known list.")

    for value, count in sorted(Counter(i["complexity"] for _, i in inspections).items()):
        if value not in KNOWN_COMPLEXITY:
            look.append(f"Complexity value {value!r} appears {count} times. "
                        f"The reader guide describes only {', '.join(KNOWN_COMPLEXITY)}.")

    cited = Counter()
    for _, inspection in inspections:
        for violation in inspection["violations"] + inspection["corrected_violations"]:
            if violation["category"] not in KNOWN_CATEGORIES:
                must_fix.append(f"Category {violation['category']!r} is not one of the county's three.")
            cited[section_of(violation["code"]) or violation["code"]] += 1
    unnoted = {section: n for section, n in cited.items() if section not in noted_sections}
    facts.append(f"{len(cited)} food code sections are cited; "
                 f"{len(cited) - len(unnoted)} have a reader note.")
    for section, n in sorted(unnoted.items()):
        look.append(f"No reader note for section {section} (cited {n} times). "
                    f"It will show the county's title only.")

    no_routine = [f for f in public if facility_status(f) is None]
    if no_routine:
        many = len(no_routine) != 1
        look.append(f"{len(no_routine)} public {'facilities have' if many else 'facility has'} "
                    f"no routine inspection and will read "
                    f"\"No routine inspection on record yet\".")
    places = Counter(place_of(f["address"]) for f in public)
    for place, count in sorted((p, n) for p, n in places.items() if p):
        facts.append(f"Community: {place}: {count}.")
    for facility in public:
        if place_of(facility["address"]) is None:
            look.append(f"No community could be read from the address of {facility['name']} "
                        f"({facility['address']}). It is left out of the community filter only.")
    by_address = Counter(f["address"] for f in public)
    for address, count in sorted(by_address.items()):
        if count > 1:
            look.append(f"{count} public records share the address {address}. Each Facility ID "
                        f"stays its own record; check the names tell them apart.")
    by_name = Counter(f["name"].casefold() for f in public)
    for name, count in sorted(by_name.items()):
        if count > 1:
            look.append(f"{count} public records share the name {name.upper()}. "
                        f"Readers will tell them apart by address only.")

    for facility in facilities:
        if not facility["name"].strip() or not facility["address"].strip():
            must_fix.append(f"{facility['facility_id']} has a blank name or address.")
    if not public:
        must_fix.append("No facility is in scope: the lookup would be empty.")
    return {"facts": facts, "look": look, "must_fix": must_fix}


def render(result):
    lines = ["# Archive preflight", "", "## What the archive holds", ""]
    lines += [f"- {fact}" for fact in result["facts"]]
    lines += ["", "## Worth a look", ""]
    lines += [f"- {item}" for item in result["look"]] or ["Nothing."]
    lines += ["", "## Must fix", ""]
    lines += [f"- {item}" for item in result["must_fix"]] or ["Nothing."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    args = parser.parse_args(argv)
    result = check(load_all(args.archive), glossary_sections())
    sys.stdout.reconfigure(encoding="utf-8")
    print(render(result))
    return 1 if result["must_fix"] else 0


if __name__ == "__main__":
    sys.exit(main())
