"""Fetch one facility page and parse it."""

from scraper.config import BASE
from scraper.parse import parse_facility


def facility_url(source_id):
    return f"{BASE}formFacility.xsp?id={source_id}"


def fetch_facility(portal, source_id):
    """Facility fields plus history entries for one list row."""
    facility = parse_facility(portal.get(facility_url(source_id)))
    facility["source_id"] = source_id
    return facility
