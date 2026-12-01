"""Pure HTML -> dict parsers for the three HealthSpace page types.

No network, no clock. Every function raises ParseError rather than guess:
a selector that matches nothing, a category, tag or inspection type outside
the known lists, or a summary that disagrees with the parsed report.
"""

import re
from datetime import datetime

from bs4 import BeautifulSoup

from scraper.config import (
    KNOWN_CATEGORIES,
    KNOWN_INSPECTION_TYPES,
    KNOWN_OBSERVATION_TAGS,
    KNOWN_VIOLATION_SECTIONS,
)


class ParseError(Exception):
    """The page did not match what the parser was built against."""


# ---------------------------------------------------------------- helpers

def _soup(html):
    return BeautifulSoup(html, "html.parser")


def _text(node):
    """Visible text with non-breaking spaces and runs of whitespace folded."""
    return re.sub(r"\s+", " ", node.get_text().replace("\xa0", " ")).strip()


def _one(scope, id_suffix, what):
    """The single element whose id ends with id_suffix, or raise."""
    found = scope.find_all(id=re.compile(re.escape(id_suffix) + r"$"))
    if len(found) != 1:
        raise ParseError(f"{what}: expected 1 element with id ending "
                         f"'{id_suffix}', found {len(found)}")
    return found[0]


def _date(text, fmt, what):
    try:
        return datetime.strptime(text, fmt).date().isoformat()
    except ValueError:
        raise ParseError(f"{what}: cannot read date {text!r}") from None


def _yes_no(text, what):
    if text == "Yes":
        return True
    if text == "No":
        return False
    raise ParseError(f"{what}: expected Yes or No, got {text!r}")


# ---------------------------------------------------------- facility list

_LIST_CLICK = re.compile(
    r"repeatFacilities_(\d+)__id\d+_clientSide_onclick\(thisEvent\)\s*\{\s*"
    r'location = "formFacility\.xsp\?id=([0-9A-Fa-f]{32})"'
)


def parse_facility_list(html):
    """One list page -> {"rows": [...], "has_next": bool}.

    Each row: source_id (the portal's document id for the facility page),
    name, address, last_inspection (ISO date or None), type.
    """
    soup = _soup(html)
    targets = {int(i): unid.upper() for i, unid in _LIST_CLICK.findall(html)}
    trs = soup.select("table.table tbody tr")
    if not trs:
        raise ParseError("facility list: no rows in table.table")

    rows = []
    for tr in trs:
        name_el = _one(tr, ":facilityNameLink", "facility list row name")
        index = int(re.search(r"repeatFacilities:(\d+):", name_el["id"]).group(1))
        if index not in targets:
            raise ParseError(f"facility list row {index}: no click target found")

        last = _text(_one(tr, ":lastInspectionCF2", "facility list row last inspection"))
        if not last.startswith("Last inspection:"):
            raise ParseError(f"facility list row {index}: unexpected text {last!r}")
        last = last[len("Last inspection:"):].strip()

        ftype = _text(_one(tr, ":detailSubTypeCF2", "facility list row type"))
        if not ftype.startswith("Type:"):
            raise ParseError(f"facility list row {index}: unexpected text {ftype!r}")

        rows.append({
            "source_id": targets[index],
            "name": _text(name_el),
            "address": _text(_one(tr, ":detailCF1", "facility list row address")),
            "last_inspection": _date(last, "%b %d, %Y", "facility list row") if last else None,
            "type": ftype[len("Type:"):].strip(),
        })

    next_holders = soup.find_all(id=re.compile(r"pager\d*__Next$"))
    if not next_holders:
        raise ParseError("facility list: no Next pager control")
    has_next = any(h.find("a") is not None for h in next_holders)
    return {"rows": rows, "has_next": has_next}


# ---------------------------------------------------------- facility page

_SUMMARY_LABELS = {
    "priority": "priority",
    "priority foundation": "priority_foundation",
    "core": "core",
    "repeat": "repeat",
}
_HISTORY_CLICK = re.compile(
    r"repeatInspections_(\d+)__id\d+_clientSide_onclick[\s\S]*?"
    r'var inspunid = "([0-9A-Fa-f]{32})"'
)


def parse_history_summary(text):
    """'1 priority, 2 core, 1 repeat' or 'No items found' -> counts dict."""
    counts = {key: 0 for key in _SUMMARY_LABELS.values()}
    if text == "No items found":
        return counts
    for part in text.split(","):
        match = re.fullmatch(r"(\d+) ([a-z ]+)", part.strip())
        if not match or match.group(2) not in _SUMMARY_LABELS:
            raise ParseError(f"history summary: cannot read {part.strip()!r} in {text!r}")
        key = _SUMMARY_LABELS[match.group(2)]
        if counts[key]:
            raise ParseError(f"history summary: {match.group(2)!r} listed twice in {text!r}")
        counts[key] = int(match.group(1))
    return counts


def parse_facility(html):
    """A facility page -> facility fields plus its inspection history."""
    soup = _soup(html)
    last = _text(_one(soup, ":lastInspectionCF1", "facility last inspection"))
    facility = {
        "facility_id": _text(_one(soup, ":documentIdCF1", "facility id")),
        "name": _text(_one(soup, ":nameCF1", "facility name")),
        "address": _text(_one(soup, ":facilityAddressCF1", "facility address")),
        "type": _text(_one(soup, ":subTypeCF1", "facility type")),
        "status": _text(_one(soup, ":statusCF1", "facility status")),
        "phone": _text(_one(soup, ":phoneCF1", "facility phone")),
        "last_inspection": _date(last, "%b %d, %Y", "facility page") if last else None,
        "history": [],
    }
    if not re.fullmatch(r"[A-Z0-9]+-[A-Z0-9]+", facility["facility_id"]):
        raise ParseError(f"facility id has an unexpected form: {facility['facility_id']!r}")

    _one(soup, ":repeatInspections", "inspection history container")
    targets = {int(i): unid.upper() for i, unid in _HISTORY_CLICK.findall(html)}
    for tr in soup.find_all("tr", id=re.compile(r":repeatInspectionsTR$")):
        index = int(re.search(r"repeatInspections:(\d+):", tr["id"]).group(1))
        if index not in targets:
            raise ParseError(f"history entry {index}: no click target found")
        heading = _text(_one(tr, ":inspectionSummaryCF1", "history entry heading"))
        match = re.fullmatch(r"(\d{1,2}-[A-Za-z]{3}-\d{4}) - (.+)", heading)
        if not match:
            raise ParseError(f"history entry {index}: cannot read heading {heading!r}")
        if match.group(2) not in KNOWN_INSPECTION_TYPES:
            raise ParseError(f"history entry {index}: unknown inspection type {match.group(2)!r}")
        summary = _text(_one(tr, ":inspectionTestCF1", "history entry summary"))
        facility["history"].append({
            "source_id": targets[index],
            "date": _date(match.group(1), "%d-%b-%Y", "history entry"),
            "type": match.group(2),
            "summary": summary,
            "summary_counts": parse_history_summary(summary),
        })

    if facility["last_inspection"] and not facility["history"]:
        raise ParseError("facility lists a last inspection but no history entries")
    return facility


# ------------------------------------------------------ inspection report

_OBSERVATION_LABEL = re.compile(r"Observation((?: \([^()]+\))*):")
_CORRECT_BY = re.compile(r"\s*Correct By: (\d{1,2}-[A-Za-z]{3}-\d{4})\s*$")


def _parse_violation(panel):
    category = _text(_one(panel, ":violationCritSetLink1", "violation category"))
    if category not in KNOWN_CATEGORIES:
        raise ParseError(f"unknown violation category {category!r}")

    label = _text(_one(panel, ":violationCF3", "observation label"))
    match = _OBSERVATION_LABEL.fullmatch(label)
    if not match:
        raise ParseError(f"cannot read observation label {label!r}")
    tags = re.findall(r"\(([^()]+)\)", match.group(1))
    for tag in tags:
        if tag not in KNOWN_OBSERVATION_TAGS:
            raise ParseError(f"unknown observation tag {tag!r}")
    if len(set(tags)) != len(tags):
        raise ParseError(f"observation tag listed twice in {label!r}")

    correction_label = _text(_one(panel, ":violationCF5", "correction label"))
    if correction_label != "Correction:":
        raise ParseError(f"cannot read correction label {correction_label!r}")
    correction = _text(_one(panel, ":violationCF9", "correction text"))
    correct_by = None
    by = _CORRECT_BY.search(correction)
    if by:
        correct_by = _date(by.group(1), "%d-%b-%Y", "correct-by date")
        correction = correction[:by.start()].strip()
    elif "Correct By" in correction:
        raise ParseError(f"cannot read correct-by date in {correction!r}")

    return {
        "item": _text(_one(panel, ":violationSectionCF1", "violation item number")),
        "code": _text(_one(panel, ":violationCodeCF1", "violation code")),
        "title": _text(_one(panel, ":violationDescriptionCF1", "violation title")),
        "category": category,
        "repeat": "REPEAT" in tags,
        "corrected_during_inspection": "CORRECTED DURING INSPECTION" in tags,
        "observation": _text(_one(panel, ":violationCF4", "observation text")),
        "correction": correction,
        "correct_by": correct_by,
    }


def parse_inspection(html):
    """An inspection report -> one archive-shaped inspection record.

    Also returns facility_name and facility_source_id so the caller can
    confirm the report belongs to the facility it was reached from.
    """
    soup = _soup(html)
    link = _one(soup, ":facilityLink1", "report facility link")
    facility_ref = re.search(r"formFacility\.xsp\?id=([0-9A-Fa-f]{32})", link.get("href", ""))
    if not facility_ref:
        raise ParseError("report facility link has no facility id")

    insp_type = _text(_one(soup, ":inspTypeCF1", "inspection type"))
    if insp_type not in KNOWN_INSPECTION_TYPES:
        raise ParseError(f"unknown inspection type {insp_type!r}")

    record = {
        "facility_name": _text(link),
        "facility_source_id": facility_ref.group(1).upper(),
        "date": _date(_text(_one(soup, ":inspectionDateCF1", "inspection date")),
                      "%b %d, %Y", "inspection date"),
        "type": insp_type,
        "complexity": _text(_one(soup, ":riskRatingEB1", "complexity rating")),
        "reinspection_required": _yes_no(
            _text(_one(soup, ":fuiReqCF1", "re-inspection required")),
            "re-inspection required"),
        "corrected_violations": [],
        "violations": [],
    }

    container = _one(soup, ":inspCreatePanelViolations", "violations container")
    sections_seen = set()
    for title_el in container.select("div.panel-default > div.panel-heading > div.panel-title"):
        title = _text(title_el)
        if title not in KNOWN_VIOLATION_SECTIONS:
            raise ParseError(f"unknown violations section {title!r}")
        if title in sections_seen:
            raise ParseError(f"violations section {title!r} appears twice")
        sections_seen.add(title)
        section = title_el.find_parent("div", class_="panel-default")
        record[KNOWN_VIOLATION_SECTIONS[title]] = [
            _parse_violation(p) for p in section.select("div.violation-panel")
        ]
    if "Observed violations" not in sections_seen:
        raise ParseError("report has no 'Observed violations' section")

    parsed = len(record["violations"]) + len(record["corrected_violations"])
    if parsed != len(container.select("div.violation-panel")):
        raise ParseError("a violation panel sits outside the known sections")
    return record


# ------------------------------------------------------------ cross-check

def count_violations(violations):
    """Counts in the same shape as parse_history_summary."""
    counts = {key: 0 for key in _SUMMARY_LABELS.values()}
    for v in violations:
        counts[_SUMMARY_LABELS[v["category"].lower()]] += 1
        counts["repeat"] += 1 if v["repeat"] else 0
    return counts


def check_against_history(history_entry, record):
    """Raise if a parsed report disagrees with the history line it came from."""
    for key in ("date", "type"):
        if history_entry[key] != record[key]:
            raise ParseError(
                f"report {key} {record[key]!r} does not match history entry "
                f"{history_entry[key]!r}")
    counted = count_violations(record["violations"])
    if counted != history_entry["summary_counts"]:
        raise ParseError(
            f"{record['date']} {record['type']}: history summary "
            f"{history_entry['summary']!r} disagrees with parsed report {counted}")
