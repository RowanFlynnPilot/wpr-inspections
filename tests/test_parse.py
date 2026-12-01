"""Parser tests.

Three fixtures are real pages saved from the county portal on 2026-11-30:
  list_page1.html, facility_3_amigos.html,
  inspection_routine_2core_1repeat.html

Tests marked DERIVED edit the real report fixture to cover cases that have
not been captured from the live site yet (Priority items, the CORRECTED tag,
Correct By dates, Follow Up reports). They prove the parser's logic and its
failure checks. They do not prove the county's markup for those cases.
"""

import pytest

from scraper.parse import (
    ParseError,
    check_against_history,
    count_violations,
    parse_facility,
    parse_facility_list,
    parse_history_summary,
    parse_inspection,
)

REPORT = "inspection_routine_2core_1repeat.html"


# ------------------------------------------------------------------ list

def test_list_page_rows(fixture_html):
    page = parse_facility_list(fixture_html("list_page1.html"))
    assert len(page["rows"]) == 50
    assert page["has_next"] is True
    assert page["rows"][0] == {
        "source_id": "88257BA600603C658825758D006390D7",
        "name": "19TH HOLE TAVERN",
        "address": "1821 GRAND AV, SCHOFIELD WI 54476",
        "last_inspection": "2026-03-26",
        "type": "Retail Food - Serving Meals",
    }
    assert page["rows"][2]["source_id"] == "2DF028AE81CBDFAE852587CA005DD5F8"
    assert len({r["source_id"] for r in page["rows"]}) == 50


def test_list_page_blank_last_inspection_and_types(fixture_html):
    rows = parse_facility_list(fixture_html("list_page1.html"))["rows"]
    assert sum(1 for r in rows if r["last_inspection"] is None) == 4
    assert {r["type"] for r in rows} == {
        "Retail Food - Serving Meals",
        "Retail Food - Serving Meals, Transient",
        "Retail Food - Serving Meals, Mobile",
        "Retail Food - Serving Meals, Mobile Base",
    }


def test_list_last_page_has_no_next(fixture_html):
    import re
    html, swapped = re.subn(r'<a id="[^"]*__Next__lnk"[^>]*>Next</a>', "Next",
                            fixture_html("list_page1.html"))
    assert swapped == 2  # a pager above the table and one below
    assert parse_facility_list(html)["has_next"] is False


def test_list_without_rows_raises():
    with pytest.raises(ParseError, match="no rows"):
        parse_facility_list("<html><body>403 Forbidden</body></html>")


def test_list_row_without_click_target_raises(fixture_html):
    html = fixture_html("list_page1.html").replace(
        "formFacility.xsp?id=88257BA600603C658825758D006390D7", "formFacility.xsp?id=")
    with pytest.raises(ParseError, match="no click target"):
        parse_facility_list(html)


# -------------------------------------------------------------- facility

def test_facility_fields(fixture_html):
    fac = parse_facility(fixture_html("facility_3_amigos.html"))
    assert fac["facility_id"] == "RMEH-CANN2L"
    assert fac["name"] == "3 AMIGOS"
    assert fac["address"] == "668 MARATECH AV, MARATHON, WI 54448"
    assert fac["type"] == "Retail Food - Serving Meals"
    assert fac["status"] == "Permitted"
    assert fac["phone"] == "715 443-0020"
    assert fac["last_inspection"] == "2026-03-03"


def test_facility_history(fixture_html):
    history = parse_facility(fixture_html("facility_3_amigos.html"))["history"]
    assert [(h["date"], h["type"], h["summary"]) for h in history] == [
        ("2026-03-03", "Routine", "2 core, 1 repeat"),
        ("2025-03-11", "Routine", "1 priority foundation, 2 core"),
        ("2024-05-13", "Routine", "3 priority foundation, 1 core"),
        ("2023-05-01", "Routine", "2 core"),
    ]
    assert history[0]["source_id"] == "9405531788B59A7386258DAF006AB5AA"
    assert history[1]["source_id"] == "A0003DC014FB29B186258C4A0047FA1D"
    assert history[0]["summary_counts"] == {
        "priority": 0, "priority_foundation": 0, "core": 2, "repeat": 1}


def test_facility_unknown_inspection_type_raises(fixture_html):
    html = fixture_html("facility_3_amigos.html").replace(
        "3-Mar-2026&nbsp;-&nbsp;Routine", "3-Mar-2026&nbsp;-&nbsp;Complaint")
    with pytest.raises(ParseError, match="unknown inspection type 'Complaint'"):
        parse_facility(html)


def test_facility_missing_field_raises(fixture_html):
    html = fixture_html("facility_3_amigos.html").replace("documentIdCF1", "somethingElse")
    with pytest.raises(ParseError, match="facility id"):
        parse_facility(html)


@pytest.mark.parametrize("text, expected", [
    ("No items found", (0, 0, 0, 0)),
    ("2 core", (0, 0, 2, 0)),
    ("1 priority, 1 priority foundation, 2 core, 1 repeat", (1, 1, 2, 1)),
])
def test_history_summary(text, expected):
    counts = parse_history_summary(text)
    assert (counts["priority"], counts["priority_foundation"],
            counts["core"], counts["repeat"]) == expected


@pytest.mark.parametrize("text", ["2 critical", "core", "", "1 core, 2 core"])
def test_history_summary_unknown_raises(text):
    with pytest.raises(ParseError):
        parse_history_summary(text)


# ---------------------------------------------------------------- report

def test_report_main_fields(fixture_html):
    rec = parse_inspection(fixture_html(REPORT))
    assert rec["facility_name"] == "3 AMIGOS"
    assert rec["facility_source_id"] == "2DF028AE81CBDFAE852587CA005DD5F8"
    assert rec["date"] == "2026-03-03"
    assert rec["type"] == "Routine"
    assert rec["complexity"] == "Moderate"
    assert rec["reinspection_required"] is False
    assert rec["corrected_violations"] == []


def test_report_violations(fixture_html):
    violations = parse_inspection(fixture_html(REPORT))["violations"]
    assert violations == [
        {
            "item": "49",
            "code": "4-601.11 (C)",
            "title": "NON-FOOD CONTACT SURFACES - CLEAN",
            "category": "Core",
            "repeat": False,
            "corrected_during_inspection": False,
            "observation": "Cooler and freezer door handles, bottom surfaces, and door "
                           "seals contain dried food debris and/or residue.",
            "correction": "Clean and remove dust, dirt, food residue, and other debris "
                          "from all non-food contact surfaces of equipment.",
            "correct_by": None,
        },
        {
            "item": "38",
            "code": "6-202.15 (A) (3)",
            "title": "INSECTS AND RODENTS - OUTER OPENINGS - SOLID, SELF-CLOSING AND "
                     "TIGHT FITTING DOORS",
            "category": "Core",
            "repeat": True,
            "corrected_during_inspection": False,
            "observation": "Rear receiving door seal has gap at bottom that may not "
                           "prevent entrance of pests.",
            "correction": "Provide a self-closing and tight fitting door to prevent the "
                          "entrance of insects or rodents.",
            "correct_by": None,
        },
    ]


def test_report_agrees_with_its_history_line(fixture_html):
    history = parse_facility(fixture_html("facility_3_amigos.html"))["history"]
    record = parse_inspection(fixture_html(REPORT))
    check_against_history(history[0], record)  # does not raise


def test_report_disagreeing_with_history_raises(fixture_html):
    history = parse_facility(fixture_html("facility_3_amigos.html"))["history"]
    record = parse_inspection(fixture_html(REPORT))
    with pytest.raises(ParseError, match="disagrees"):
        check_against_history(history[1], dict(record, date="2025-03-11"))
    with pytest.raises(ParseError, match="does not match history entry"):
        check_against_history(history[1], record)


def test_report_unknown_category_raises(fixture_html):
    html = fixture_html(REPORT).replace('class="btn btn-xs btn-info">Core</a>',
                                        'class="btn btn-xs btn-info">Critical</a>', 1)
    with pytest.raises(ParseError, match="unknown violation category 'Critical'"):
        parse_inspection(html)


def test_report_unknown_tag_raises(fixture_html):
    html = fixture_html(REPORT).replace("Observation&nbsp;(REPEAT):",
                                        "Observation&nbsp;(VOLUNTARY CLOSURE):")
    with pytest.raises(ParseError, match="unknown observation tag 'VOLUNTARY CLOSURE'"):
        parse_inspection(html)


def test_report_unknown_type_raises(fixture_html):
    html = fixture_html(REPORT).replace('inspTypeCF1">Routine<', 'inspTypeCF1">Complaint<')
    with pytest.raises(ParseError, match="unknown inspection type 'Complaint'"):
        parse_inspection(html)


def test_report_unknown_section_raises(fixture_html):
    html = fixture_html(REPORT).replace("Observed violations", "Pending violations")
    with pytest.raises(ParseError, match="unknown violations section"):
        parse_inspection(html)


def test_report_missing_violations_container_raises(fixture_html):
    html = fixture_html(REPORT).replace("inspCreatePanelViolations\"", "gone\"")
    with pytest.raises(ParseError, match="violations container"):
        parse_inspection(html)


# ------------------------------------------------------- DERIVED fixtures

def _derived_priority(html):
    """First item becomes a Priority, repeat, corrected on site, with a date."""
    html = html.replace('class="btn btn-xs btn-info">Core</a>',
                        'class="btn btn-xs btn-info">Priority</a>', 1)
    html = html.replace(
        'class="label label-primary">Observation:</span>',
        'class="label label-primary">Observation&nbsp;(REPEAT)&nbsp;'
        '(CORRECTED DURING INSPECTION):</span>', 1)
    return html.replace(
        "from all non-food contact surfaces of equipment.</span>",
        "from all non-food contact surfaces of equipment. Correct By: 17-Mar-2026</span>")


def test_derived_tags_category_and_correct_by(fixture_html):
    first = parse_inspection(_derived_priority(fixture_html(REPORT)))["violations"][0]
    assert first["category"] == "Priority"
    assert first["repeat"] is True
    assert first["corrected_during_inspection"] is True
    assert first["correct_by"] == "2026-03-17"
    assert first["correction"].endswith("surfaces of equipment.")
    assert count_violations([first]) == {
        "priority": 1, "priority_foundation": 0, "core": 0, "repeat": 1}


def test_derived_priority_foundation_category(fixture_html):
    html = fixture_html(REPORT).replace('class="btn btn-xs btn-info">Core</a>',
                                        'class="btn btn-xs btn-info">Priority Foundation</a>')
    violations = parse_inspection(html)["violations"]
    assert {v["category"] for v in violations} == {"Priority Foundation"}


def test_derived_follow_up_with_corrected_section(fixture_html):
    html = fixture_html(REPORT)
    start = html.index('<div class="violation-panel panel panel-info">')
    end = html.index('<div class="violation-panel panel panel-info">', start + 10)
    one_panel = html[start:end]
    corrected = (
        '<div class="row"><div class="panel panel-default"><div class="panel-heading">'
        '<div class="panel-title">Corrected violations</div></div>'
        '<div class="panel-body">' + one_panel + "</div></div></div>")
    html = html.replace('</div><div class="row"></div><div class="row"></div>',
                        "</div>" + corrected + '<div class="row"></div>', 1)
    html = html.replace('inspTypeCF1">Routine<', 'inspTypeCF1">Follow Up<')
    assert "Corrected violations" in html

    rec = parse_inspection(html)
    assert rec["type"] == "Follow Up"
    assert len(rec["violations"]) == 2
    assert [v["item"] for v in rec["corrected_violations"]] == ["49"]
