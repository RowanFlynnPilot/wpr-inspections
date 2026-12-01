"""Importing hand-saved pages, using the three real fixtures."""

import re
import shutil

import pytest

from scraper import archive
from scraper.import_saved import ImportProblem, classify, facility_source_id, import_saved
from scraper.parse import ParseError
from tests.conftest import FIXTURES

FACILITY = "facility_3_amigos.html"
REPORT = "inspection_routine_2core_1repeat.html"
SOURCE_ID = "2DF028AE81CBDFAE852587CA005DD5F8"


def one_inspection_facility():
    """The real facility page with its history cut down to the one fixtured report."""
    html = (FIXTURES / FACILITY).read_text(encoding="utf-8")
    html, cut = re.subn(
        r'<tr id="[^"]*repeatInspections:[123]:repeatInspectionsTR"[\s\S]*?</tr>', "", html)
    assert cut == 3
    return html


@pytest.fixture
def folder(tmp_path):
    saved = tmp_path / "saved"
    saved.mkdir()
    (saved / "3 AMIGOS.html").write_text(one_inspection_facility(), encoding="utf-8")
    shutil.copy(FIXTURES / REPORT, saved / "report march 2026.htm")
    return saved


def test_pages_are_recognised_by_content(fixture_html):
    assert classify(fixture_html(FACILITY)) == "facility"
    assert classify(fixture_html(REPORT)) == "inspection"
    with pytest.raises(ImportProblem):
        classify(fixture_html("list_page1.html"))


def test_facility_id_from_script_or_saved_from_comment(fixture_html):
    html = fixture_html(FACILITY)
    assert facility_source_id(html) == SOURCE_ID
    stamped = ("<!-- saved from url=(0091)https://www.healthspace.com/Clients/WI/Marathon/"
               "Web.nsf/formFacility.xsp?id=" + "AB" * 16 + " -->\n" + html)
    assert facility_source_id(stamped) == "AB" * 16
    with pytest.raises(ImportProblem, match="cannot tell which facility"):
        facility_source_id(html.replace("var facunid", "var other"))


def test_import_writes_the_archive(folder, tmp_path):
    out = tmp_path / "archive"
    import_saved(folder, out, "2026-12-01", log=lambda _: None)
    stored = archive.load_facility(out, "RMEH-CANN2L")
    assert stored["source_id"] == SOURCE_ID
    assert [(i["date"], i["type"]) for i in stored["inspections"]] == [("2026-03-03", "Routine")]
    assert len(stored["inspections"][0]["violations"]) == 2

    # Importing the same folder again changes nothing but last_seen.
    import_saved(folder, out, "2026-12-08", log=lambda _: None)
    again = archive.load_facility(out, "RMEH-CANN2L")
    assert again["inspections"] == stored["inspections"]
    assert (again["first_seen"], again["last_seen"]) == ("2026-12-01", "2026-12-08")


def test_missing_reports_are_named_and_nothing_is_written(tmp_path):
    saved = tmp_path / "saved"
    saved.mkdir()
    shutil.copy(FIXTURES / FACILITY, saved / "facility.html")
    shutil.copy(FIXTURES / REPORT, saved / "report.html")
    out = tmp_path / "archive"
    with pytest.raises(ImportProblem, match="2025-03-11 Routine, 2024-05-13 Routine, 2023-05-01 Routine"):
        import_saved(saved, out, "2026-12-01", log=lambda _: None)
    assert not out.exists()


def test_report_without_its_facility_page_raises(tmp_path):
    saved = tmp_path / "saved"
    saved.mkdir()
    shutil.copy(FIXTURES / REPORT, saved / "report.html")
    with pytest.raises(ImportProblem, match="facility's page is not in the folder"):
        import_saved(saved, tmp_path / "archive", "2026-12-01")


def test_report_not_in_history_raises(folder, tmp_path):
    html = (FIXTURES / REPORT).read_text(encoding="utf-8").replace(
        'inspectionDateCF1">Mar 3, 2026<', 'inspectionDateCF1">Mar 4, 2026<')
    (folder / "report march 2026.htm").write_text(html, encoding="utf-8")
    with pytest.raises(ImportProblem, match="no Routine on 2026-03-04 in its history"):
        import_saved(folder, tmp_path / "archive", "2026-12-01")


def test_failure_policy_still_applies_and_names_the_file(folder, tmp_path):
    html = (FIXTURES / REPORT).read_text(encoding="utf-8").replace(
        'class="btn btn-xs btn-info">Core</a>', 'class="btn btn-xs btn-info">Critical</a>', 1)
    (folder / "report march 2026.htm").write_text(html, encoding="utf-8")
    with pytest.raises(ParseError, match="report march 2026.htm: unknown violation category"):
        import_saved(folder, tmp_path / "archive", "2026-12-01")


def test_changed_report_for_an_archived_inspection_raises(folder, tmp_path):
    out = tmp_path / "archive"
    import_saved(folder, out, "2026-12-01", log=lambda _: None)
    html = (FIXTURES / REPORT).read_text(encoding="utf-8").replace(
        "Rear receiving door seal", "Front door seal")
    (folder / "report march 2026.htm").write_text(html, encoding="utf-8")
    with pytest.raises(archive.ArchiveConflict):
        import_saved(folder, out, "2026-12-08", log=lambda _: None)


def test_empty_folder_and_duplicates_raise(folder, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ImportProblem, match="no .html files"):
        import_saved(empty, tmp_path / "archive", "2026-12-01")
    shutil.copy(folder / "3 AMIGOS.html", folder / "copy.html")
    with pytest.raises(ImportProblem, match="in the folder twice"):
        import_saved(folder, tmp_path / "archive", "2026-12-01")
