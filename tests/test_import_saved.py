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


# ------------------------------------------- the check and the county's list

from scraper.county_list import (  # noqa: E402
    COLUMNS, CountyListProblem, checklist, read_county_list, same_place)
from scraper.import_saved import format_review, is_ready, main, review_folder  # noqa: E402


def county_file(path, rows, header=COLUMNS):
    from datetime import datetime
    from openpyxl import Workbook
    book = Workbook()
    sheet = book.active
    sheet.append(list(header))
    for name, street, city, kind, day in rows:
        sheet.append([name, street, city, "54448", kind, datetime.fromisoformat(day)])
    book.save(path)
    return path


LISTED = [
    ("3 Amigos", "668 Maratech Av", "MARATHON", "Routine", "2026-03-03"),
    ("ZEPHYR MART", "1 MAIN ST", "WAUSAU", "Other", "2026-03-09"),
    ("3 AMIGOS", "668 MARATECH AV", "MARATHON", "Re-inspection", "2026-03-20"),
    ("3 AMIGOS", "12 OTHER RD", "WAUSAU", "Routine", "2026-03-05"),
]


def test_check_lists_every_gap_at_once_and_writes_nothing(tmp_path):
    saved = tmp_path / "saved"
    saved.mkdir()
    shutil.copy(FIXTURES / FACILITY, saved / "facility.html")
    shutil.copy(FIXTURES / REPORT, saved / "report.html")
    (saved / "stray.html").write_text("<html>the list page</html>", encoding="utf-8")
    out = tmp_path / "archive"
    review = review_folder(saved, lambda fid: archive.load_facility(out, fid))
    text = format_review(review)
    assert not is_ready(review)
    assert "stray.html: not a facility page or an inspection report" in text
    for wanted in ("2025-03-11  Routine", "2024-05-13  Routine", "2023-05-01  Routine"):
        assert wanted in text
    assert "2026-03-03  Routine" not in text          # that one is in the folder
    assert text.endswith("Not ready. Nothing has been written.")
    assert not out.exists()


def test_check_passes_a_folder_the_import_accepts(folder, tmp_path, capsys):
    out = tmp_path / "archive"
    review = review_folder(folder, lambda fid: archive.load_facility(out, fid))
    assert is_ready(review)
    assert "3 AMIGOS, 668 MARATECH AV, MARATHON, WI 54448: 1 saved, 0 already archived" in format_review(review)
    with pytest.raises(SystemExit) as stop:
        main([str(folder), "--archive", str(out), "--check"])
    assert stop.value.code == 0 and "Ready to import." in capsys.readouterr().out
    assert not out.exists()
    import_saved(folder, out, "2026-12-01", log=lambda _: None)      # and the import agrees


def test_check_reports_an_orphan_report_and_a_changed_archive(folder, tmp_path):
    out = tmp_path / "archive"
    import_saved(folder, out, "2026-12-01", log=lambda _: None)
    html = (FIXTURES / REPORT).read_text(encoding="utf-8").replace(
        'inspectionDateCF1">Mar 3, 2026<', 'inspectionDateCF1">Mar 4, 2026<')
    (folder / "odd.html").write_text(html, encoding="utf-8")
    review = review_folder(folder, lambda fid: archive.load_facility(out, fid))
    assert any("no Routine on 2026-03-04 in its history" in p for p in review["problems"])
    assert review["facilities"][0]["stored"] == [("2026-03-03", "Routine")]

    (folder / "odd.html").unlink()
    (folder / "3 AMIGOS.html").unlink()
    review = review_folder(folder, lambda fid: archive.load_facility(out, fid))
    assert any("that facility's page is not in the folder" in p for p in review["problems"])


def test_county_list_is_read_strictly(tmp_path):
    visits = read_county_list(county_file(tmp_path / "march.xlsx", LISTED))
    assert visits[0] == {"name": "3 Amigos", "address": "668 Maratech Av", "city": "MARATHON",
                         "zip": "54448", "type": "Routine", "date": "2026-03-03"}
    assert [v["type"] for v in visits] == ["Routine", "Other", "Re-inspection", "Routine"]   # as the county wrote them
    with pytest.raises(CountyListProblem, match="expected the columns"):
        read_county_list(county_file(tmp_path / "bad.xlsx", LISTED, header=("Name", "Address") + COLUMNS[2:]))
    with pytest.raises(CountyListProblem, match="lists no visits"):
        read_county_list(county_file(tmp_path / "empty.xlsx", []))


def test_checklist_is_alphabetical_and_marks_only_what_the_archive_holds(folder, tmp_path):
    out = tmp_path / "archive"
    import_saved(folder, out, "2026-12-01", log=lambda _: None)
    visits = read_county_list(county_file(tmp_path / "march.xlsx", LISTED))
    text = checklist(visits, archive.load_all(out), "March 2026")
    assert "4 visits at 3 places" in text
    heads = [line for line in text.splitlines() if line.startswith("## ")]
    assert heads == ["## 3 AMIGOS", "## 3 Amigos", "## ZEPHYR MART"]
    assert "668 Maratech Av, MARATHON (archived as RMEH-CANN2L)" in text
    assert "- [x] 2026-03-03  Routine (an inspection on this date is already archived)" in text
    assert "- [ ] 2026-03-20  Re-inspection" in text
    # Same name at another address is another place: never matched to this record.
    assert "12 OTHER RD, WAUSAU\n" in text and "- [ ] 2026-03-05  Routine" in text
    assert not same_place(visits[3], archive.load_all(out)["RMEH-CANN2L"])
    assert checklist(visits, {}).count("[x]") == 0


def test_check_against_the_county_list_names_places_not_saved(folder, tmp_path):
    visits = read_county_list(county_file(tmp_path / "march.xlsx", LISTED))
    review = review_folder(folder, lambda fid: None)
    text = format_review(review, visits)
    assert "ZEPHYR MART, 1 MAIN ST, WAUSAU: 2026-03-09 Other" in text
    assert "3 AMIGOS, 12 OTHER RD, WAUSAU: 2026-03-05 Routine" in text
    assert "668 Maratech Av, MARATHON:" not in text
    assert "Every place on the county's list has a page" in format_review(review, visits[:1])


def test_a_checklist_can_be_written_into_a_folder_that_does_not_exist_yet(tmp_path):
    from scraper.county_list import main as checklist_main
    out = tmp_path / "out" / "new" / "checklist.md"
    checklist_main([str(county_file(tmp_path / "march.xlsx", LISTED)), "--archive", str(tmp_path / "archive"),
                    "-o", str(out)])
    assert out.read_text("utf-8").startswith("# Pages to save from the county portal: march")


def test_the_import_reports_one_inspection_in_the_singular(folder, tmp_path):
    said = []
    import_saved(folder, tmp_path / "archive", "2026-12-01", log=said.append)
    assert said == ["RMEH-CANN2L  3 AMIGOS: 1 inspection archived"]


def test_check_flags_a_saved_page_whose_address_the_county_lists_under_another_name(folder, tmp_path):
    from scraper.county_list import read_county_list
    from scraper.import_saved import format_review, other_names, review_folder
    review = review_folder(folder, lambda fid: None)
    renamed = read_county_list(county_file(tmp_path / "a.xlsx", [
        ("CUATRO AMIGOS", "668 MARATECH AV", "MARATHON", "Routine", "2026-03-03")]))
    assert other_names(review, renamed) == [
        ("3 AMIGOS", "668 MARATECH AV, MARATHON, WI 54448", "CUATRO AMIGOS")]
    text = format_review(review, renamed)
    assert "Same address, different name" in text
    assert "saved page: 3 AMIGOS, 668 MARATECH AV, MARATHON, WI 54448; county's list: CUATRO AMIGOS" in text
    # Same name, however the county capitalizes it: nothing to flag.
    same = read_county_list(county_file(tmp_path / "b.xlsx", [
        ("3 Amigos", "668 Maratech Av", "MARATHON", "Routine", "2026-03-03")]))
    assert other_names(review, same) == []
    assert "Same address, different name" not in format_review(review, same)
