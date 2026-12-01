"""The append-only archive: one JSON file per Facility ID.

Rules (CLAUDE.md, "Archive"):
- Inspection key is (facility_id, date, type).
- A run only adds inspections whose key is absent.
- A stored key that reappears with different content raises. Nothing is
  overwritten and nothing is kept twice. A human decides.
- Facility-level fields update in place. last_seen is the last run that
  found the facility on the list.
"""

import json
import os
import re
from pathlib import Path

from scraper.parse import count_violations

FACILITY_FIELDS = ("name", "address", "type", "status", "phone")
FACILITY_ID = re.compile(r"[A-Z0-9]+-[A-Z0-9]+")


class ArchiveConflict(Exception):
    """The county's copy of a stored inspection no longer matches the archive."""


def inspection_key(inspection):
    return (inspection["date"], inspection["type"])


def county_content(inspection):
    """The inspection as the county published it, without our bookkeeping."""
    return {k: v for k, v in inspection.items() if k != "archived_on"}


def facility_path(archive_dir, facility_id):
    if not FACILITY_ID.fullmatch(facility_id):
        raise ValueError(f"not a Facility ID: {facility_id!r}")
    return Path(archive_dir) / f"{facility_id}.json"


def load_facility(archive_dir, facility_id):
    """The stored facility, or None if this Facility ID is new."""
    path = facility_path(archive_dir, facility_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_all(archive_dir):
    """Every stored facility, as {facility_id: facility}."""
    out = {}
    for path in sorted(Path(archive_dir).glob("*.json")):
        facility = json.loads(path.read_text(encoding="utf-8"))
        if facility["facility_id"] != path.stem:
            raise ValueError(f"{path.name} holds Facility ID {facility['facility_id']!r}")
        out[path.stem] = facility
    return out


def write_facility(archive_dir, facility):
    """Write one facility file whole, via a temp file, so a crash cannot half-write."""
    path = facility_path(archive_dir, facility["facility_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(facility, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def missing_history(existing, history):
    """History entries whose (date, type) key is not in the archive yet.

    Raises if the page lists the same key twice: the key could not tell the
    two reports apart, so neither is stored until a human looks.
    """
    keys = [inspection_key(entry) for entry in history]
    for key in keys:
        if keys.count(key) > 1:
            raise ArchiveConflict(f"history lists {key[0]} {key[1]} more than once")
    stored = {inspection_key(i) for i in existing["inspections"]} if existing else set()
    return [entry for entry in history if inspection_key(entry) not in stored]


def check_stored_against_history(existing, history):
    """Raise if the county's history line for a stored inspection has changed.

    This compares, without refetching the report, the stored inspection's
    report id and violation counts against what the facility page shows now.
    """
    if not existing:
        return
    stored = {inspection_key(i): i for i in existing["inspections"]}
    for entry in history:
        inspection = stored.get(inspection_key(entry))
        if inspection is None:
            continue
        label = f"{existing['facility_id']} {entry['date']} {entry['type']}"
        if inspection["source_id"] != entry["source_id"]:
            raise ArchiveConflict(
                f"{label}: the county now points to a different report "
                f"({entry['source_id']}, archived {inspection['source_id']})")
        if count_violations(inspection["violations"]) != entry["summary_counts"]:
            raise ArchiveConflict(
                f"{label}: the county now summarises this as {entry['summary']!r}, "
                f"which disagrees with the archived report")


def merge_facility(existing, facility, new_inspections, run_date):
    """Pure: the facility file after this run. Never drops or edits an inspection."""
    if existing and existing["facility_id"] != facility["facility_id"]:
        raise ValueError("merge_facility called across two Facility IDs")

    inspections = list(existing["inspections"]) if existing else []
    stored = {inspection_key(i): i for i in inspections}
    for new in new_inspections:
        key = inspection_key(new)
        if key in stored:
            if county_content(stored[key]) != county_content(new):
                raise ArchiveConflict(
                    f"{facility['facility_id']} {key[0]} {key[1]}: fetched report "
                    f"differs from the archived one")
            continue
        # archived_on is ours, not the county's: the run that first stored it.
        added = dict(new, archived_on=run_date)
        stored[key] = added
        inspections.append(added)
    inspections.sort(key=inspection_key)

    merged = {"facility_id": facility["facility_id"]}
    merged.update({field: facility[field] for field in FACILITY_FIELDS})
    merged["source_id"] = facility["source_id"]
    merged["first_seen"] = existing["first_seen"] if existing else run_date
    merged["last_seen"] = run_date
    merged["inspections"] = inspections
    return merged


def touch_last_seen(existing, run_date):
    """Pure: the facility with last_seen moved to this run. Nothing else changes."""
    return dict(existing, last_seen=run_date)
