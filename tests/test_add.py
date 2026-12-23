"""Adding a reply or a note through build.add, on the invented demo archive."""

import json

import pytest

from build.add import Stop, find_facilities, main, with_entry
from build.build_public import build
from tests.conftest import FIXTURES

ARCHIVE = FIXTURES / "demo_archive"


def answers(*lines):
    """An `ask` that hands back each line in turn and fails if asked for more."""
    waiting = list(lines)

    def ask(_prompt):
        return waiting.pop(0)
    ask.left = waiting
    return ask


@pytest.fixture
def files(tmp_path):
    replies, notes = tmp_path / "replies.json", tmp_path / "notes.json"
    replies.write_text("{}\n", encoding="utf-8")
    notes.write_text("{}\n", encoding="utf-8")
    return replies, notes


def run(argv, ask=answers(), said=None):
    said = [] if said is None else said
    main(argv + ["--archive", str(ARCHIVE)], ask=ask, say=said.append)
    return "\n".join(said)


def test_a_reply_is_asked_for_checked_shown_and_written(files, tmp_path):
    replies, notes = files
    ask = answers("halvorsen", "", "2026-11-20", "Sam Halvorsen, owner", "Phone call to the number on the license",
                  "We replaced the cooler the same week", "and retrained the line staff.", "",
                  "Thank you to our customers.", "", "", "yes")
    shown = run(["reply", "--file", str(replies)], ask)
    assert ask.left == []
    assert "No criticism of the inspector" in shown                  # the rules come first
    assert "2026-11-12  Routine" in shown                            # the inspections to choose from
    assert "  We replaced the cooler the same week and retrained the line staff.\n  Thank you to our customers.\n" in shown
    assert "Sam Halvorsen, owner, about the 2026-11-12 inspection" in shown   # default: the most recent
    assert "(17 of 200 words)" in shown
    assert json.loads(replies.read_text("utf-8")) == {"DEMO-HALVO2": [{
        "about": "2026-11-12", "received": "2026-11-20", "from": "Sam Halvorsen, owner",
        "confirmed": "Phone call to the number on the license",
        # One empty line while pasting is a paragraph break, and it is kept.
        "text": "We replaced the cooler the same week and retrained the line staff.\n\nThank you to our customers."}]}
    # And the build accepts the file as written.
    build(ARCHIVE, tmp_path / "out", "2026-12-22", demo=True, notes_path=notes, replies_path=replies)
    detail = json.loads((tmp_path / "out" / "facility" / "DEMO-HALVO2.json").read_text("utf-8"))
    assert detail["replies"][0]["from"] == "Sam Halvorsen, owner"


def test_everything_can_be_given_on_the_command_line(files, tmp_path):
    replies, _ = files
    text = tmp_path / "reply.txt"
    text.write_text("First line.\n\nSecond   line.\n", encoding="utf-8")
    run(["reply", "--file", str(replies), "--restaurant", "DEMO-HALVO2", "--about", "2026-11-12",
         "--received", "2026-11-19", "--from", "Sam Halvorsen, owner", "--confirmed", "Email",
         "--text-file", str(text), "--yes"])
    assert json.loads(replies.read_text("utf-8"))["DEMO-HALVO2"][0]["text"] == "First line.\n\nSecond line."


@pytest.mark.parametrize("change, reason", [
    (["--about", "2026-02-02"], "no inspection dated 2026-02-02"),
    (["--received", "2026-01-01"], "before the inspection it answers"),
    (["--from", " "], "no 'from'"),
    (["--confirmed", ""], "no 'confirmed'"),
    (["--text", "word " * 201], "201 words; the limit is 200"),
    (["--restaurant", "nowhere bistro"], "no restaurant in the archive matches"),
    (["--restaurant", "sample"], "use the Facility ID"),
])
def test_a_bad_reply_is_refused_and_the_file_is_untouched(files, change, reason):
    replies, _ = files
    given = {"--restaurant": "DEMO-HALVO2", "--about": "2026-11-12", "--received": "2026-11-19",
             "--from": "Sam Halvorsen, owner", "--confirmed": "Email", "--text": "Short reply."}
    given[change[0]] = change[1]
    argv = ["reply", "--file", str(replies), "--yes"] + [part for pair in given.items() for part in pair]
    with pytest.raises(SystemExit) as stop:
        run(argv)
    assert str(stop.value).startswith("Nothing written:") and reason in str(stop.value)
    assert replies.read_text("utf-8") == "{}\n"


def test_saying_no_or_repeating_an_entry_writes_nothing(files):
    replies, _ = files
    argv = ["reply", "--file", str(replies), "--restaurant", "DEMO-HALVO2", "--about", "2026-11-12",
            "--received", "2026-11-19", "--from", "Sam Halvorsen, owner", "--confirmed", "Email",
            "--text", "Short reply."]
    with pytest.raises(SystemExit, match="not added"):
        run(argv, answers("no"))
    assert replies.read_text("utf-8") == "{}\n"
    run(argv, answers("y"))
    with pytest.raises(SystemExit, match="already in the file"):
        run(argv + ["--yes"])
    assert len(json.loads(replies.read_text("utf-8"))["DEMO-HALVO2"]) == 1


def test_a_name_that_matches_several_offers_a_numbered_choice(files):
    _, notes = files
    said = []
    ask = answers("sample", "2", "2026-12-20", "The county corrected the address on this record.", "", "", "yes")
    run(["note", "--file", str(notes)], ask, said)
    picked = find_facilities({f["facility_id"]: f for f in map(json.loads, (p.read_text("utf-8") for p in sorted(ARCHIVE.glob("*.json"))))}, "sample")[1]
    assert f"  2. {picked['name']}, {picked['address']}  ({picked['facility_id']})" in said
    assert json.loads(notes.read_text("utf-8")) == {picked["facility_id"]: [
        {"date": "2026-12-20", "text": "The county corrected the address on this record."}]}


def test_a_bad_note_is_refused(files):
    _, notes = files
    with pytest.raises(SystemExit, match="is not YYYY-MM-DD"):
        run(["note", "--file", str(notes), "--restaurant", "DEMO-HALVO2", "--date", "Dec. 20", "--text", "x", "--yes"])
    with pytest.raises(SystemExit, match="has no text"):
        run(["note", "--file", str(notes), "--restaurant", "DEMO-HALVO2", "--date", "2026-12-20", "--text", " ", "--yes"])
    assert notes.read_text("utf-8") == "{}\n"


def test_adding_keeps_what_was_there():
    before = {"B-2": [{"date": "2026-01-01", "text": "Kept."}]}
    after = with_entry(before, "A-1", {"date": "2026-02-02", "text": "New."})
    assert after == {"A-1": [{"date": "2026-02-02", "text": "New."}], "B-2": [{"date": "2026-01-01", "text": "Kept."}]}
    assert before == {"B-2": [{"date": "2026-01-01", "text": "Kept."}]}
    with pytest.raises(Stop):
        with_entry(after, "B-2", {"date": "2026-01-01", "text": "Kept."})
