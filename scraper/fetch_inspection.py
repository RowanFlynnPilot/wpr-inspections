"""Fetch one inspection report, parse it and check it against its history line."""

from scraper.config import BASE, INSPECTION_DB
from scraper.parse import ParseError, check_against_history, parse_inspection


def inspection_url(facility_source_id, inspection_source_id):
    return (f"{BASE}formInspection.xsp?databaseName={INSPECTION_DB}"
            f"&documentId={inspection_source_id}"
            f"&id={facility_source_id.lower()}&action=openDocument")


def to_archive_record(parsed, history_entry, facility_source_id):
    """Pure: confirm a parsed report belongs here, return the archive record."""
    if parsed["facility_source_id"] != facility_source_id.upper():
        raise ParseError(
            f"report {history_entry['source_id']} belongs to another facility "
            f"({parsed['facility_name']})")
    check_against_history(history_entry, parsed)
    return {
        "date": parsed["date"],
        "type": parsed["type"],
        "complexity": parsed["complexity"],
        "reinspection_required": parsed["reinspection_required"],
        "source_id": history_entry["source_id"],
        "corrected_violations": parsed["corrected_violations"],
        "violations": parsed["violations"],
    }


def fetch_inspection(portal, facility_source_id, history_entry):
    """One archive-shaped inspection record for one history entry."""
    html = portal.get(inspection_url(facility_source_id, history_entry["source_id"]))
    return to_archive_record(parse_inspection(html), history_entry, facility_source_id)
