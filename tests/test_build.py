"""Status, public data and monthly summary, run on the invented demo archive."""

import json

import pytest

from build import build_public, status
from build.build_month import build_month, previous_month
from build.build_public import NothingToPublish, build, build_detail, build_index
from tests.conftest import FIXTURES


def v(category, repeat=False, corrected=False):
    return {"item": "1", "code": "1-1", "title": "T", "category": category, "repeat": repeat,
            "corrected_during_inspection": corrected, "observation": "", "correction": "",
            "correct_by": None}


def routine(day, violations=(), reinspect=False, kind="Routine"):
    return {"date": day, "type": kind, "complexity": "Moderate",
            "reinspection_required": reinspect, "source_id": "A" * 32,
            "corrected_violations": [], "violations": list(violations)}


def fac(*inspections):
    return {"facility_id": "TEST-000001", "inspections": list(inspections)}


# ------------------------------------------------------------- classify

@pytest.mark.parametrize("violations, reinspect, expected", [
    ([], False, status.CLEAN),
    ([v("Core"), v("Core")], False, status.CORE_ONLY),
    ([v("Priority Foundation"), v("Core")], False, status.PF_ONLY),
    ([v("Priority", corrected=True), v("Core")], False, status.PRIORITY_CORRECTED),
    ([v("Priority", corrected=True), v("Priority")], False, status.PRIORITY_FOLLOWUP),
    ([v("Priority", corrected=True)], True, status.PRIORITY_FOLLOWUP),
    ([v("Priority")], False, status.PRIORITY_FOLLOWUP),
    ([v("Core")], True, status.PRIORITY_FOLLOWUP),
])
def test_classify_follows_the_table(violations, reinspect, expected):
    assert status.classify(routine("2026-01-01", violations, reinspect)) == expected


def test_repeat_flag_only_counts_priority_items():
    assert status.has_repeat_priority(routine("2026-01-01", [v("Priority", repeat=True)]))
    assert not status.has_repeat_priority(routine("2026-01-01", [v("Core", repeat=True)]))


def test_status_uses_the_most_recent_routine_only():
    facility = fac(routine("2024-01-01", [v("Priority")]),
                   routine("2026-01-01", [v("Core")]),
                   routine("2026-06-01", kind="Pre-inspection"))
    result = status.facility_status(facility)
    assert (result["status"], result["date"]) == (status.CORE_ONLY, "2026-01-01")


def test_no_routine_means_no_status():
    assert status.facility_status(fac(routine("2026-06-01", kind="Pre-inspection"))) is None
    assert status.facility_status(fac()) is None


def test_clean_streak_stops_at_the_first_priority():
    facility = fac(routine("2022-01-01"),
                   routine("2023-01-01", [v("Priority", corrected=True)]),
                   routine("2024-01-01", [v("Core")]),
                   routine("2025-01-01", [v("Priority Foundation")]),
                   routine("2025-06-01", [v("Priority")], kind="Follow Up"),
                   routine("2026-01-01"))
    assert status.clean_streak(facility) == 3
    assert status.clean_streak(facility, as_of="2024-12-31") == 1
    assert status.clean_streak(facility, as_of="2023-06-01") == 0


@pytest.mark.parametrize("observed, outcome", [
    ([], status.FOLLOWUP_CLEAR),
    ([v("Core")], status.FOLLOWUP_NO_PRIORITY),
    ([v("Priority")], status.FOLLOWUP_PRIORITY_PRESENT),
])
def test_follow_up_is_attached_not_merged(observed, outcome):
    facility = fac(routine("2026-10-06", [v("Priority")], reinspect=True),
                   routine("2026-10-27", observed, kind="Follow Up"))
    result = status.facility_status(facility)
    assert result["status"] == status.PRIORITY_FOLLOWUP  # the Routine's, unchanged
    assert result["date"] == "2026-10-06"
    assert result["follow_up"]["date"] == "2026-10-27"
    assert result["follow_up"]["outcome"] == outcome


def test_follow_up_before_the_latest_routine_is_not_attached():
    facility = fac(routine("2025-10-06", [v("Priority")], reinspect=True),
                   routine("2025-10-27", kind="Follow Up"),
                   routine("2026-10-01"))
    assert status.facility_status(facility)["follow_up"] is None


def test_follow_up_mode_ignore(monkeypatch):
    monkeypatch.setattr(status, "FOLLOW_UP_MODE", "ignore")
    facility = fac(routine("2026-10-06", [v("Priority")]),
                   routine("2026-10-27", kind="Follow Up"))
    assert status.facility_status(facility)["follow_up"] is None


# ------------------------------------------------------------ demo data

def test_demo_statuses(demo_archive):
    got = {fid: (s["status"] if (s := status.facility_status(f)) else None)
           for fid, f in demo_archive.items()}
    assert got == {
        "DEMO-HERON1": status.PF_ONLY,
        "DEMO-HALVO2": status.PRIORITY_CORRECTED,
        "DEMO-LARKS3": status.CLEAN,
        "DEMO-MAPLE4": status.PRIORITY_CORRECTED,
        "DEMO-RIVER5": status.PRIORITY_FOLLOWUP,
        "DEMO-PINES6": status.CORE_ONLY,
        "DEMO-CEDAR7": status.PRIORITY_FOLLOWUP,
        "DEMO-JUNIP8": None,
        "DEMO-FAIRS9": status.PRIORITY_FOLLOWUP,
    }
    assert status.facility_status(demo_archive["DEMO-HALVO2"])["has_repeat_priority"] is True
    assert status.facility_status(demo_archive["DEMO-LARKS3"])["clean_streak"] == 3
    assert status.facility_status(demo_archive["DEMO-HERON1"])["foundation_correct_by"] == "2026-09-01"
    assert status.facility_status(demo_archive["DEMO-RIVER5"])["follow_up"] == {
        "date": "2026-10-27", "outcome": status.FOLLOWUP_CLEAR, "reinspection_required": False}


# ---------------------------------------------------------- public data

def test_index_is_alphabetical_and_filtered_by_the_allow_list(demo_archive):
    index = build_index(demo_archive)
    names = [row["name"] for row in index]
    assert names == sorted(names, key=str.casefold)
    assert "Sample County Fair Corn Stand" not in names  # Transient: archived, not published
    assert len(index) == 8
    assert set(index[0]) == {"id", "name", "address", "place", "status"}


def test_index_carries_no_score_grade_or_rank(demo_archive):
    text = json.dumps(build_index(demo_archive)).lower()
    for word in ("score", "grade", "rank", "worst"):
        assert word not in text


def test_allow_list_is_the_only_filter(demo_archive, monkeypatch):
    monkeypatch.setattr(build_public, "ALLOWED_FACILITY_TYPES",
                        ("Retail Food - Serving Meals", "Retail Food - Serving Meals, Transient"))
    assert len(build_index(demo_archive)) == 9


def test_detail_keeps_every_inspection_newest_first(demo_archive):
    detail = build_detail(demo_archive["DEMO-RIVER5"], demo=True)
    assert [(i["date"], i["type"]) for i in detail["inspections"]] == [
        ("2026-10-27", "Follow Up"), ("2026-10-06", "Routine"), ("2025-09-03", "Routine")]
    assert detail["inspections"][0]["corrected_violations"][0]["code"] == "4-501.114 (A)"
    assert detail["inspections"][0]["report_url"] is None
    assert "phone" not in detail


def test_detail_links_real_reports_to_the_county(demo_archive):
    detail = build_detail(demo_archive["DEMO-MAPLE4"])
    assert detail["inspections"][0]["report_url"].startswith(
        "https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/formInspection.xsp?")


def test_build_writes_files_and_swaps_whole(tmp_path):
    out = tmp_path / "data"
    (out / "facility").mkdir(parents=True)
    (out / "facility" / "STALE-000001.json").write_text("{}")
    (out / "month").mkdir()
    (out / "month" / "2026-10.json").write_text("{}")

    count = build(FIXTURES / "demo_archive", out, "2026-11-30", demo=True)
    assert count == 8
    assert json.loads((out / "meta.json").read_text("utf-8")) == {
        "updated": "2026-11-30", "demo": True, "facility_count": 8, "streak_threshold": 3,
        # The lookup says it is partial, and how far back it goes.
        "complete": False, "earliest_inspection": "2024-08-21",
        # Invented data keeps the ordinary display; a real build gets the minimum.
        "small_month": 0,
        # When a record was last added, and no "out of date" line on invented data.
        "last_added": "2026-11-30", "stale_after_days": 0}
    from build.config import SMALL_MONTH
    build(FIXTURES / "demo_archive", tmp_path / "real", "2026-11-30", demo=False,
          notes_path=FIXTURES / "demo_notes.json", replies_path=FIXTURES / "demo_replies.json")
    assert json.loads((tmp_path / "real" / "meta.json").read_text("utf-8"))["small_month"] == SMALL_MONTH == 10
    assert json.loads((tmp_path / "real" / "meta.json").read_text("utf-8"))["stale_after_days"] == 45
    assert len(json.loads((out / "index.json").read_text("utf-8"))["facilities"]) == 8
    assert len(list((out / "facility").glob("*.json"))) == 8
    assert not (out / "facility" / "STALE-000001.json").exists()
    assert (out / "month" / "2026-10.json").exists()
    assert not (tmp_path / "data.staging").exists()


def test_empty_archive_is_never_published(tmp_path):
    out = tmp_path / "data"
    out.mkdir()
    (out / "index.json").write_text("last good")
    with pytest.raises(NothingToPublish):
        build(tmp_path / "empty-archive", out, "2026-11-30")
    assert (out / "index.json").read_text() == "last good"


# ------------------------------------------------------ monthly summary

def test_month_summary_november(demo_archive):
    month = build_month(demo_archive, "2026-11")
    assert month["inspections"] == 5  # the Transient stand's are out of scope anyway
    assert month["inspections_by_type"] == {"Follow Up": 1, "Pre-inspection": 1, "Routine": 3}
    assert month["no_priority_count"] == 2
    assert month["no_priority_share"] == 0.4
    assert month["priority_codes"] == [
        {"code": "2-301.14", "title": "WHEN TO WASH", "count": 2},
        {"code": "3-501.16 (A) (2) AND (B)", "title": "TCS FOOD - COLD HOLDING", "count": 1},
    ]
    assert [(p["name"], p["type"]) for p in month["persistent"]] == [
        ("Cedar Lane Grill", "Follow Up"), ("Halvorsen's Supper Club", "Routine")]
    assert month["streaks"] == []


def test_month_summary_streak_is_named_the_month_it_is_reached(demo_archive):
    october = build_month(demo_archive, "2026-10")
    assert [(s["name"], s["clean_streak"]) for s in october["streaks"]] == [("Larkspur Cafe", 3)]
    assert october["persistent"] == []
    assert october["priority_codes"] == [
        {"code": "4-501.114 (A)", "title": "CHEMICAL SANITIZER - CONCENTRATION", "count": 1}]


def test_month_summary_names_facilities_in_two_lists_only(demo_archive):
    month = build_month(demo_archive, "2026-11")
    named_keys = {k for k, val in month.items() if "Cedar Lane" in json.dumps(val)
                  or "Halvorsen" in json.dumps(val) or "Three Pines" in json.dumps(val)}
    assert named_keys == {"persistent"}


def test_month_with_no_inspections():
    month = build_month({}, "2020-01")
    assert (month["inspections"], month["no_priority_share"]) == (0, None)


def test_months_in_lists_in_scope_months_only(demo_archive):
    from build.build_month import months_in
    months = months_in(demo_archive)
    assert months == sorted(months)
    assert "2026-11" in months and "2024-08" in months
    assert "2026-08" in months  # Blue Heron's; the Transient stand's alone would not count


def test_story_notes_state_the_month_and_name_only_the_allowed_lists(demo_archive):
    from build.story_notes import story_notes
    notes = story_notes(build_month(demo_archive, "2026-11"), build_month(demo_archive, "2026-10"))
    assert notes.startswith("# Restaurant inspections, November 2026: reporting notes")
    assert ("5 inspections (1 follow up, 1 pre-inspection, 3 routine). "
            "2 of 5 (40%) recorded no priority violation.") in notes
    assert "October 2026, for comparison: 3 inspections" in notes
    assert "| 2-301.14 | WHEN TO WASH | 2 |" in notes
    assert "**Cedar Lane Grill**, 15 Sample Pkwy, Rothschild. Follow Up inspection Nov. 17, 2026." in notes
    assert "**Halvorsen's Supper Club**" in notes
    # Inspected in November, but in neither named list: must not appear.
    assert "Three Pines" not in notes and "Juniper" not in notes
    facts = notes.split("## Before this runs")[0].lower()
    for word in ("worst", "dirtiest", "rank", "grade", "score"):
        assert word not in facts


def test_story_notes_say_when_a_named_restaurant_has_replied(demo_archive):
    from build.replies import load_replies
    from build.story_notes import story_notes
    replies = load_replies(FIXTURES / "demo_replies.json", demo_archive)
    summary = build_month(demo_archive, "2026-11")
    notes = story_notes(summary, replies=replies)
    line = next(l for l in notes.splitlines() if l.startswith("- **Halvorsen's Supper Club**"))
    assert line.endswith("The restaurant has replied about its Nov. 12, 2026 inspection; "
                         "the reply is printed on its record. Read it before writing.")
    # The reply's words and how it was confirmed stay out of the notes.
    reply = json.loads((FIXTURES / "demo_replies.json").read_text("utf-8"))["DEMO-HALVO2"][0]
    assert reply["text"] not in notes and reply["confirmed"] not in notes
    # Nobody else gains a mention, and without replies the notes are unchanged.
    assert notes.count("has replied") == 1
    assert story_notes(summary) == notes.replace(line, line.split(" The restaurant has replied")[0])
    # A reply for a restaurant the summary does not name adds nothing.
    other = {"DEMO-NOBODY": replies["DEMO-HALVO2"]}
    assert story_notes(summary, replies=other) == story_notes(summary)


def test_story_notes_warn_off_a_percentage_for_a_small_month(demo_archive):
    from build.story_notes import story_notes
    small = build_month(demo_archive, "2026-11")
    assert "Only 5 inspections are archived for this month. Use the counts, not the percentage" in story_notes(small)
    assert "Only " not in story_notes(dict(small, inspections=10))
    assert "Only " not in story_notes(build_month({}, "2020-01"))


def test_story_notes_for_a_quiet_month(demo_archive):
    from build.story_notes import story_notes
    notes = story_notes(build_month(demo_archive, "2026-10"))
    assert "**Larkspur Cafe**, 120 Sample St, Wausau. Routine inspection Oct. 14, 2026." in notes
    assert "## Persistent problems (may be named)\n\nNone this month." in notes
    assert "No in-scope inspections" in story_notes(build_month({}, "2020-01"))


def test_build_month_all_writes_an_index_of_months(tmp_path):
    from build.build_month import main
    main(["--all", "--archive", str(FIXTURES / "demo_archive"), "--out", str(tmp_path)])
    index = json.loads((tmp_path / "month" / "index.json").read_text("utf-8"))
    assert index["months"] == sorted(index["months"])
    assert index["months"][-1] == "2026-11"
    for month in index["months"]:
        assert (tmp_path / "month" / f"{month}.json").exists()
    assert [t["month"] for t in index["trend"]] == index["months"]
    assert index["trend"][-1] == {"month": "2026-11", "inspections": 5, "no_priority_share": 0.4}
    assert set(index["trend"][0]) == {"month", "inspections", "no_priority_share"}  # no names


def test_digest_lists_what_the_latest_run_added(demo_archive):
    from build.digest import digest, latest_run
    assert latest_run(demo_archive) == "2026-11-30"
    text = digest(demo_archive, "2026-11-30")
    assert text.startswith("# New inspection records since Nov. 30, 2026")
    assert "5 inspections at 4 facilities." in text
    listed = [line.split("**")[1] for line in text.splitlines() if line.startswith("- **")]
    assert listed == sorted(listed, key=str.casefold)
    assert ("- **Halvorsen's Supper Club**, 9100 Sample Rd, Marathon. Routine Nov. 12, 2026: "
            "1 priority, 1 priority foundation, 1 core, 1 repeat. "
            "County labels: priority item marked REPEAT.") in text
    assert "Follow Up Nov. 17, 2026: 1 priority. County labels: re-inspection required; " \
           "priority item observed at follow-up." in text
    assert "Juniper Street Bakery**, 9 Sample Ln, Wausau. Pre-inspection Nov. 20, 2026: No items found." in text
    assert "Larkspur" not in text   # archived by the earlier run


def test_digest_marks_out_of_scope_types_and_handles_quiet_weeks(demo_archive):
    from build.digest import digest
    everything = digest(demo_archive, "2026-11-23")
    assert ("Sample County Fair Corn Stand**, Fairgrounds, Wausau "
            "_(not in the public lookup: Retail Food - Serving Meals, Transient)_.") in everything
    assert "Nothing new was archived." in digest(demo_archive, "2026-12-01")
    for word in ("worst", "rank", "score", "grade"):
        assert word not in everything.lower()


def test_preflight_reports_the_demo_archive(demo_archive):
    from build.check import check, glossary_sections, render
    noted = glossary_sections()
    assert {"3-501.16", "4-501.114", "6-301.11"} <= noted and len(noted) > 60
    result = check(demo_archive, noted)
    assert result["must_fix"] == []
    assert "9 facilities, 19 inspections archived." in result["facts"]
    assert "8 facilities will be in the public lookup." in result["facts"]
    assert "Type: Retail Food - Serving Meals, Transient: 1 (archived only)." in result["facts"]
    assert any("1 public facility has no routine inspection" in line for line in result["look"])
    assert not any("No reader note" in line for line in result["look"])   # demo codes all have notes
    assert render(result).startswith("# Archive preflight")


def test_preflight_flags_gaps_and_surprises(demo_archive):
    import copy
    from build.check import check
    archived = copy.deepcopy(demo_archive)
    maple = archived["DEMO-MAPLE4"]
    maple["inspections"][-1]["violations"][0]["code"] = "9-999.99 (A)"
    maple["inspections"][-1]["complexity"] = "Pre-packaged"
    archived["DEMO-PINES6"]["address"] = maple["address"]
    result = check(archived, {"3-501.16"})
    look = "\n".join(result["look"])
    assert "No reader note for section 9-999.99 (cited 1 times)" in look
    assert "Complexity value 'Pre-packaged' appears 1 times" in look
    assert f"2 public records share the address {maple['address']}" in look
    assert result["must_fix"] == []

    archived["DEMO-HERON1"]["name"] = " "
    maple["inspections"][0]["type"] = "Complaint"
    must = "\n".join(check(archived, set())["must_fix"])
    assert "DEMO-HERON1 has a blank name or address." in must
    assert "Inspection type 'Complaint' is not in the known list." in must


def test_preflight_refuses_an_empty_lookup():
    from build.check import check
    assert check({}, set())["must_fix"] == ["No facility is in scope: the lookup would be empty."]


def test_previous_month_wraps_the_year():
    from datetime import date
    assert previous_month(date(2026, 12, 1)) == "2026-11"
    assert previous_month(date(2027, 1, 4)) == "2026-12"


# ------------------------------------------------- community and notes

from build.notes import NotesError, check_notes  # noqa: E402
from build.place import place_of  # noqa: E402


@pytest.mark.parametrize("address, place", [
    ("1821 GRAND AV, SCHOFIELD WI 54476", "Schofield"),       # real list page
    ("668 MARATECH AV, MARATHON, WI 54448", "Marathon"),      # real facility page
    ("100 MAIN ST, SUITE B, WAUSAU WI 54401-1234", "Wausau"),
    ("5 COUNTY ROAD N, RIB MOUNTAIN, WI", "Rib Mountain"),
    ("48 Sample Ave, Mosinee", "Mosinee"),                    # demo archive
    ("NO COMMA HERE WI 54401", None),
    ("12 ELM ST, 54401", None),
])
def test_place_is_read_from_the_address_or_left_out(address, place):
    assert place_of(address) == place


def test_index_rows_carry_the_community(demo_archive):
    places = {row["id"]: row["place"] for row in build_index(demo_archive)}
    assert places["DEMO-CEDAR7"] == "Rothschild"
    assert all(places.values())


def test_notes_are_checked_and_newest_first():
    notes = check_notes({"A-1": [{"date": "2026-01-05", "text": " old "},
                                 {"date": "2026-03-01", "text": "new"}]}, {"A-1", "B-2"})
    assert notes == {"A-1": [{"date": "2026-03-01", "text": "new"},
                             {"date": "2026-01-05", "text": "old"}]}


@pytest.mark.parametrize("bad", [
    {"NOPE-1": [{"date": "2026-01-05", "text": "x"}]},          # not in the archive
    {"A-1": [{"date": "Jan. 5", "text": "x"}]},                 # bad date
    {"A-1": [{"date": "2026-01-05", "text": "  "}]},            # no text
    {"A-1": [{"date": "2026-01-05", "text": "x", "by": "me"}]},  # unexpected field
    {"A-1": []},
    [],
])
def test_a_bad_note_stops_the_build(bad):
    with pytest.raises(NotesError):
        check_notes(bad, {"A-1"})


def test_notes_reach_only_their_own_record(tmp_path):
    out = tmp_path / "data"
    build(FIXTURES / "demo_archive", out, "2026-11-30", demo=True,
          notes_path=FIXTURES / "demo_notes.json")
    cedar = json.loads((out / "facility" / "DEMO-CEDAR7.json").read_text("utf-8"))
    river = json.loads((out / "facility" / "DEMO-RIVER5.json").read_text("utf-8"))
    assert [n["date"] for n in cedar["notes"]] == ["2026-11-20"]
    assert river["notes"] == []
    # A note never touches the county's record or the status built from it.
    plain = build_detail(json.loads(
        (FIXTURES / "demo_archive" / "DEMO-CEDAR7.json").read_text("utf-8")), demo=True)
    assert {k: v for k, v in cedar.items() if k != "notes"} == {k: v for k, v in plain.items() if k != "notes"}


# --- Story graphics (build/story_graphics.py) ---

def test_newsletter_block_is_countywide_stamped_and_links_only_when_given():
    from build.story_graphics import newsletter_block
    summary = {
        "month": "2026-11", "inspections": 5, "no_priority_count": 2, "no_priority_share": 0.4,
        "priority_codes": [{"code": "2-301.14", "title": "WHEN TO WASH", "count": 2},
                           {"code": "3-501.16 (A)", "title": "TCS FOOD <COLD>", "count": 1}],
        "persistent": [{"name": "Cedar Lane Grill"}],
    }
    block = newsletter_block(summary, demo=True)
    assert "November 2026" in block and ">40%<" in block and "(2 of 5)" in block
    assert "2 times" in block and "1 time<" in block
    assert "&lt;Cold&gt;" in block                              # county text is escaped, never trusted as HTML
    assert "Cedar Lane Grill" not in block                      # nothing but countywide figures
    assert "Every figure here is invented" in block
    assert "<a " not in block
    real = newsletter_block(summary, demo=False, link="https://example.org/lookup?a=1&b=2")
    assert "invented" not in real
    assert 'href="https://example.org/lookup?a=1&amp;b=2"' in real


def test_story_graphics_refuse_a_month_that_was_not_built(tmp_path):
    from build.story_graphics import GraphicsProblem, load_summary
    with pytest.raises(GraphicsProblem, match="Build the embed first"):
        load_summary(tmp_path)
    data = tmp_path / "data" / "month"
    data.mkdir(parents=True)
    (data / "index.json").write_text('{"months": ["2026-10"]}', "utf-8")
    with pytest.raises(GraphicsProblem, match="no summary for 2026-11"):
        load_summary(tmp_path, "2026-11")


# ------------------------------------------------- replies from restaurants

from build.replies import RepliesError, check_replies  # noqa: E402
from build.config import REPLY_MAX_WORDS  # noqa: E402

GOOD_REPLY = {"about": "2026-03-01", "received": "2026-03-04", "from": " Ann Example, owner ",
              "confirmed": "Called the number on the license.", "text": " We fixed it. "}


def test_replies_are_checked_and_never_publish_how_they_were_confirmed():
    older = dict(GOOD_REPLY, about="2026-01-05", received="2026-01-09", text="Earlier.")
    checked = check_replies({"A-1": [older, GOOD_REPLY]}, {"A-1": {"2026-03-01", "2026-01-05"}})
    assert checked == {"A-1": [
        {"about": "2026-03-01", "received": "2026-03-04", "from": "Ann Example, owner", "text": "We fixed it."},
        {"about": "2026-01-05", "received": "2026-01-09", "from": "Ann Example, owner", "text": "Earlier."},
    ]}


def test_a_reply_at_the_word_limit_is_accepted():
    assert REPLY_MAX_WORDS == 200          # Shereen, 2026-12-15
    full = dict(GOOD_REPLY, text="word " * REPLY_MAX_WORDS)
    assert check_replies({"A-1": [full]}, {"A-1": {"2026-03-01"}})["A-1"]


@pytest.mark.parametrize("change", [
    {"about": "2026-02-02"},                        # no such inspection under this Facility ID
    {"received": "2026-02-01"},                     # received before the inspection it answers
    {"from": "  "},                                 # unnamed
    {"confirmed": ""},                              # nobody checked who sent it
    {"text": "word " * (REPLY_MAX_WORDS + 1)},      # over the limit
    {"about": "March 1"},
    {"extra": "field"},
])
def test_a_bad_reply_stops_the_build(change):
    with pytest.raises(RepliesError):
        check_replies({"A-1": [dict(GOOD_REPLY, **change)]}, {"A-1": {"2026-03-01"}})
    with pytest.raises(RepliesError):
        check_replies({"B-2": [GOOD_REPLY]}, {"A-1": {"2026-03-01"}})    # not in the archive
    with pytest.raises(RepliesError):
        check_replies({"A-1": [{k: v for k, v in GOOD_REPLY.items() if k != "confirmed"}]}, {"A-1": {"2026-03-01"}})


def test_replies_reach_only_their_own_record_and_change_nothing_else(tmp_path):
    out = tmp_path / "data"
    build(FIXTURES / "demo_archive", out, "2026-11-30", demo=True,
          replies_path=FIXTURES / "demo_replies.json")
    halvo = json.loads((out / "facility" / "DEMO-HALVO2.json").read_text("utf-8"))
    assert [(r["about"], r["from"]) for r in halvo["replies"]] == [("2026-11-12", "Sam Halvorsen, owner")]
    assert "confirmed" not in halvo["replies"][0]
    assert json.loads((out / "facility" / "DEMO-RIVER5.json").read_text("utf-8"))["replies"] == []
    plain = build_detail(json.loads((FIXTURES / "demo_archive" / "DEMO-HALVO2.json").read_text("utf-8")), demo=True)
    assert {k: v for k, v in halvo.items() if k != "replies"} == {k: v for k, v in plain.items() if k != "replies"}
    # The status and the list are the same with or without a reply.
    index = json.loads((out / "index.json").read_text("utf-8"))
    assert all("replies" not in row and "reply" not in row for row in index["facilities"])


def test_reply_word_limit_is_the_same_in_the_build_and_the_embed():
    import re
    from build.config import REPLY_MAX_WORDS
    from build.build_public import ROOT
    js = (ROOT / "web" / "src" / "config.js").read_text("utf-8")
    assert int(re.search(r"REPLY_MAX_WORDS = (\d+)", js).group(1)) == REPLY_MAX_WORDS


def test_the_launch_sized_demo_is_repeatable_and_passes_the_preflight(tmp_path):
    from build.check import check
    from demo.make_launch_demo import make
    from scraper.archive import load_all
    assert make(tmp_path / "a") == make(tmp_path / "b") == 41
    first = {p.name: p.read_bytes() for p in (tmp_path / "a").glob("*.json")}
    assert first == {p.name: p.read_bytes() for p in (tmp_path / "b").glob("*.json")}
    # The nine hand-written test facilities are carried over untouched.
    for original in (FIXTURES / "demo_archive").glob("*.json"):
        assert first[original.name] == original.read_bytes()
    result = check(load_all(tmp_path / "a"), set())
    assert result["must_fix"] == []
    assert "40 facilities will be in the public lookup." in result["facts"]
    assert build(tmp_path / "a", tmp_path / "data", "2026-11-30", demo=True, small_month=10) == 40
    assert json.loads((tmp_path / "data" / "meta.json").read_text("utf-8"))["small_month"] == 10
