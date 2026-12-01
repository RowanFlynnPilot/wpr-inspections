import copy
import json

import pytest

from scraper import archive
from scraper.archive import ArchiveConflict
from scraper.client import PortalBlocked, raise_if_blocked
from scraper.fetch_inspection import to_archive_record
from scraper.parse import ParseError, parse_facility, parse_inspection
from scraper.run import BackfillNotApproved, enforce_hold, pick_sample, rows_to_fetch

SOURCE_ID = "2DF028AE81CBDFAE852587CA005DD5F8"


@pytest.fixture
def facility(fixture_html):
    fac = parse_facility(fixture_html("facility_3_amigos.html"))
    fac["source_id"] = SOURCE_ID
    return fac


@pytest.fixture
def record(fixture_html, facility):
    parsed = parse_inspection(fixture_html("inspection_routine_2core_1repeat.html"))
    return to_archive_record(parsed, facility["history"][0], SOURCE_ID)


def test_record_has_archive_shape(record):
    assert list(record) == ["date", "type", "complexity", "reinspection_required",
                            "source_id", "corrected_violations", "violations"]
    assert record["source_id"] == "9405531788B59A7386258DAF006AB5AA"


def test_record_from_another_facility_raises(fixture_html, facility):
    parsed = parse_inspection(fixture_html("inspection_routine_2core_1repeat.html"))
    with pytest.raises(ParseError, match="belongs to another facility"):
        to_archive_record(parsed, facility["history"][0], "0" * 32)


def test_first_merge_creates_the_file_shape(facility, record):
    merged = archive.merge_facility(None, facility, [record], "2026-11-30")
    assert list(merged) == ["facility_id", "name", "address", "type", "status", "phone",
                            "source_id", "first_seen", "last_seen", "inspections"]
    assert merged["facility_id"] == "RMEH-CANN2L"
    assert merged["first_seen"] == merged["last_seen"] == "2026-11-30"
    assert merged["inspections"] == [dict(record, archived_on="2026-11-30")]


def test_merge_only_adds_absent_keys(facility, record):
    first = archive.merge_facility(None, facility, [record], "2026-11-30")
    older = dict(copy.deepcopy(record), date="2025-03-11", source_id="A" * 32)
    second = archive.merge_facility(first, facility, [record, older], "2026-12-07")
    assert [i["date"] for i in second["inspections"]] == ["2025-03-11", "2026-03-03"]
    assert second["inspections"][1] is first["inspections"][0]
    assert second["first_seen"] == "2026-11-30"
    assert second["last_seen"] == "2026-12-07"


def test_merge_never_drops_an_inspection_the_county_removed(facility, record):
    first = archive.merge_facility(None, facility, [record], "2026-11-30")
    second = archive.merge_facility(first, facility, [], "2026-12-07")
    assert second["inspections"] == [dict(record, archived_on="2026-11-30")]


def test_changed_content_for_a_stored_key_raises(facility, record):
    first = archive.merge_facility(None, facility, [record], "2026-11-30")
    changed = copy.deepcopy(record)
    changed["violations"][0]["observation"] = "Edited by the county."
    with pytest.raises(ArchiveConflict, match="differs from the archived one"):
        archive.merge_facility(first, facility, [changed], "2026-12-07")
    assert first["inspections"] == [dict(record, archived_on="2026-11-30")]


def test_archived_on_records_the_first_run_and_never_moves(facility, record):
    first = archive.merge_facility(None, facility, [record], "2026-11-30")
    older = dict(copy.deepcopy(record), date="2025-03-11", source_id="A" * 32)
    # The same report fetched again, plus one new to the archive.
    second = archive.merge_facility(first, facility, [record, older], "2026-12-07")
    assert {i["date"]: i["archived_on"] for i in second["inspections"]} == {
        "2026-03-03": "2026-11-30", "2025-03-11": "2026-12-07"}
    assert "archived_on" not in record   # the caller's record is not altered


def test_facility_fields_update_in_place(facility, record):
    first = archive.merge_facility(None, facility, [record], "2026-11-30")
    renamed = dict(facility, name="TRES AMIGOS", status="Closed", phone="")
    second = archive.merge_facility(first, renamed, [], "2026-12-07")
    assert (second["name"], second["status"], second["phone"]) == ("TRES AMIGOS", "Closed", "")


def test_merge_across_facility_ids_raises(facility, record):
    first = archive.merge_facility(None, facility, [record], "2026-11-30")
    with pytest.raises(ValueError, match="two Facility IDs"):
        archive.merge_facility(first, dict(facility, facility_id="RMEH-OTHER1"), [], "2026-12-07")


def test_missing_history_lists_only_unarchived_entries(facility, record):
    assert len(archive.missing_history(None, facility["history"])) == 4
    stored = archive.merge_facility(None, facility, [record], "2026-11-30")
    todo = archive.missing_history(stored, facility["history"])
    assert [e["date"] for e in todo] == ["2025-03-11", "2024-05-13", "2023-05-01"]


def test_history_with_a_duplicate_key_raises(facility):
    doubled = facility["history"] + [dict(facility["history"][0], source_id="B" * 32)]
    with pytest.raises(ArchiveConflict, match="more than once"):
        archive.missing_history(None, doubled)


def test_county_summary_change_for_a_stored_inspection_raises(facility, record):
    stored = archive.merge_facility(None, facility, [record], "2026-11-30")
    archive.check_stored_against_history(stored, facility["history"])  # unchanged: fine

    history = copy.deepcopy(facility["history"])
    history[0]["summary"] = "1 priority, 2 core"
    history[0]["summary_counts"] = {"priority": 1, "priority_foundation": 0,
                                    "core": 2, "repeat": 0}
    with pytest.raises(ArchiveConflict, match="disagrees with the archived report"):
        archive.check_stored_against_history(stored, history)


def test_county_pointing_to_a_different_report_raises(facility, record):
    stored = archive.merge_facility(None, facility, [record], "2026-11-30")
    history = copy.deepcopy(facility["history"])
    history[0]["source_id"] = "C" * 32
    with pytest.raises(ArchiveConflict, match="different report"):
        archive.check_stored_against_history(stored, history)


def test_write_and_load_round_trip(tmp_path, facility, record):
    merged = archive.merge_facility(None, facility, [record], "2026-11-30")
    archive.write_facility(tmp_path, merged)
    path = tmp_path / "RMEH-CANN2L.json"
    assert path.read_bytes().endswith(b"}\n")
    assert b"\r" not in path.read_bytes()
    assert archive.load_facility(tmp_path, "RMEH-CANN2L") == merged
    assert archive.load_all(tmp_path) == {"RMEH-CANN2L": merged}
    assert archive.load_facility(tmp_path, "RMEH-NOPE00") is None
    assert not list(tmp_path.glob("*.tmp"))


def test_facility_id_cannot_escape_the_archive_dir(tmp_path):
    with pytest.raises(ValueError, match="not a Facility ID"):
        archive.facility_path(tmp_path, "../evil")


def test_mislabelled_archive_file_raises(tmp_path, facility, record):
    merged = archive.merge_facility(None, facility, [record], "2026-11-30")
    (tmp_path / "RMEH-WRONG1.json").write_text(json.dumps(merged), encoding="utf-8")
    with pytest.raises(ValueError, match="holds Facility ID"):
        archive.load_all(tmp_path)


# ------------------------------------------------------------- run logic

def _rows(fixture_html):
    from scraper.parse import parse_facility_list
    return parse_facility_list(fixture_html("list_page1.html"))["rows"]


def test_rows_to_fetch_new_changed_and_unchanged(fixture_html, facility, record):
    rows = _rows(fixture_html)
    assert rows_to_fetch(rows, {}) == rows

    stored = archive.merge_facility(None, facility, [record], "2026-11-30")
    wanted = rows_to_fetch(rows, {"RMEH-CANN2L": stored})
    assert len(wanted) == 49 and SOURCE_ID not in {r["source_id"] for r in wanted}

    stale = dict(stored, inspections=[dict(record, date="2025-03-11")])
    assert len(rows_to_fetch(rows, {"RMEH-CANN2L": stale})) == 50


def test_pick_sample_spreads_across_types(fixture_html):
    rows = _rows(fixture_html)
    sample = pick_sample(rows, 12)
    assert len(sample) == 12
    assert len({r["source_id"] for r in sample}) == 12
    assert all(r["last_inspection"] for r in sample)
    assert {r["type"] for r in sample} == {r["type"] for r in rows if r["last_inspection"]}


def test_hold_blocks_anything_over_the_sample_limit():
    enforce_hold(40)
    with pytest.raises(BackfillNotApproved, match="limit is 40"):
        enforce_hold(41)


# ---------------------------------------------------------------- client

def test_refusals_and_bot_checks_raise():
    raise_if_blocked(200, "Marathon Web - Food - Facilities", "u")
    with pytest.raises(PortalBlocked, match="HTTP 403"):
        raise_if_blocked(403, "403 Forbidden", "u")
    with pytest.raises(PortalBlocked, match="HTTP 405"):
        raise_if_blocked(405, "Let's confirm you are human", "u")
    with pytest.raises(PortalBlocked, match="bot check"):
        raise_if_blocked(200, "Let's confirm you are human", "u")
