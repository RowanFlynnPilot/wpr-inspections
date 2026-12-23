"""Add a restaurant's reply or an editor's note without editing JSON by hand.

    python -m build.add reply
    python -m build.add note

Asks for each field, checks the entry with the same rules the build uses,
shows what will be printed, and writes the file only after a yes. Nothing is
published until the next build and deploy.

Every question can also be answered on the command line (see --help), so a
reply that arrived as a file can be added in one line:

    python -m build.add reply --restaurant halvorsen --about 2026-11-12 --from "Sam Halvorsen, owner" --confirmed "Phone call, Dec. 16" --text-file reply.txt
"""

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from build.build_public import DEFAULT_ARCHIVE
from build.config import REPLY_MAX_WORDS
from build.notes import DEFAULT_NOTES, NotesError, check_notes
from build.replies import DEFAULT_REPLIES, RepliesError, check_replies
from scraper.archive import load_all

REPLY_RULES = (
    "Before adding a reply (Shereen, 2026-12-15):\n"
    "  - Confirm who sent it, by email or phone call.\n"
    "  - No criticism of the inspector, nothing abusive or promotional.\n"
    f"  - At most {REPLY_MAX_WORDS} words. Light edits for brevity and clarity only.\n")


class Stop(Exception):
    """Nothing was written. The message says why."""


def find_facilities(archived, term):
    """Facilities whose ID equals the term, or whose name or address contains it."""
    wanted = term.strip().lower()
    if not wanted:
        return []
    exact = [f for f in archived.values() if f["facility_id"].lower() == wanted]
    if exact:
        return exact
    return sorted((f for f in archived.values()
                   if wanted in f["name"].lower() or wanted in f["address"].lower()),
                  key=lambda f: (f["name"].lower(), f["facility_id"]))


def with_entry(existing, facility_id, entry):
    """Pure: the file's contents with one more entry. An exact repeat raises."""
    if entry in existing.get(facility_id, []):
        raise Stop("that exact entry is already in the file")
    updated = {key: list(value) for key, value in existing.items()}
    updated.setdefault(facility_id, []).append(entry)
    return dict(sorted(updated.items()))


def write_json(path, data):
    """Whole file, via a temp file, so a crash cannot leave it half-written."""
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def one_line(text):
    return " ".join(text.split())


def paragraphs(text):
    """Tidy pasted text: single spaces within a paragraph, one blank line between."""
    import re
    parts = (one_line(part) for part in re.split(r"\n\s*\n", text.replace("\r\n", "\n")))
    return "\n\n".join(part for part in parts if part)


class Asker:
    """Takes each answer from the command line if given, else asks for it."""

    def __init__(self, args, ask=input, say=print):
        self.args, self.ask, self.say = args, ask, say

    def field(self, name, question, default=None):
        given = getattr(self.args, name, None)
        if given is not None:
            return given
        hint = f" [{default}]" if default else ""
        answer = self.ask(f"{question}{hint}: ").strip()
        return answer or (default or "")

    def text(self, question):
        if self.args.text is not None:
            return paragraphs(self.args.text)
        if self.args.text_file is not None:
            return paragraphs(Path(self.args.text_file).read_text(encoding="utf-8-sig"))
        self.say(f"{question} Paste it. One empty line starts a new paragraph; "
                 f"press Enter on two empty lines to finish.")
        lines = []
        while lines[-2:] != ["", ""]:
            lines.append(self.ask("").strip())
        return paragraphs("\n".join(lines))

    def restaurant(self, archived):
        term = self.field("restaurant", "Restaurant (part of the name, or the Facility ID)")
        found = find_facilities(archived, term)
        if not found:
            raise Stop(f"no restaurant in the archive matches {term!r}")
        if len(found) == 1:
            return found[0]
        if getattr(self.args, "restaurant", None) is not None:
            names = "; ".join(f"{f['name']}, {f['address']} ({f['facility_id']})" for f in found)
            raise Stop(f"{term!r} matches {len(found)} restaurants; use the Facility ID. {names}")
        for number, f in enumerate(found, start=1):
            self.say(f"  {number}. {f['name']}, {f['address']}  ({f['facility_id']})")
        choice = self.ask("Which one (number): ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(found):
            raise Stop("no restaurant chosen")
        return found[int(choice) - 1]

    def confirm(self):
        if self.args.yes:
            return
        if self.ask("Add this? Type yes: ").strip().lower() not in ("y", "yes"):
            raise Stop("not added")


def add_reply(asker, archived, path, today):
    asker.say(REPLY_RULES)
    facility = asker.restaurant(archived)
    asker.say(f"{facility['name']}, {facility['address']}  ({facility['facility_id']})")
    inspections = sorted(facility["inspections"], key=lambda i: i["date"], reverse=True)
    if not inspections:
        raise Stop("no inspection is stored for this restaurant")
    for i in inspections:
        asker.say(f"  {i['date']}  {i['type']}")
    entry = {
        "about": asker.field("about", "Date of the inspection the reply answers", inspections[0]["date"]),
        "received": asker.field("received", "Date the reply was received", today),
        "from": asker.field("sender", "Who sent it (full name, role)"),
        "confirmed": asker.field("confirmed", "How you confirmed the sender (kept on file, never published)"),
        "text": asker.text("The reply."),
    }
    existing = json.loads(Path(path).read_text(encoding="utf-8"))
    updated = with_entry(existing, facility["facility_id"], entry)
    dates = {fid: {i["date"] for i in f["inspections"]} for fid, f in archived.items()}
    try:
        check_replies(updated, dates)
    except RepliesError as problem:
        raise Stop(str(problem)) from None
    asker.say(f"\nReply from the restaurant, received {entry['received']}\n"
              + "".join(f"  {part}\n" for part in entry["text"].split("\n\n")) +
              f"  {entry['from']}, about the {entry['about']} inspection\n"
              f"  ({len(entry['text'].split())} of {REPLY_MAX_WORDS} words)\n")
    asker.confirm()
    write_json(path, updated)
    return facility, entry


def add_note(asker, archived, path, today):
    facility = asker.restaurant(archived)
    asker.say(f"{facility['name']}, {facility['address']}  ({facility['facility_id']})")
    entry = {"date": asker.field("date", "Date of the note", today),
             "text": asker.text("The note, in Wausau Pilot & Review's own words.")}
    existing = json.loads(Path(path).read_text(encoding="utf-8"))
    updated = with_entry(existing, facility["facility_id"], entry)
    try:
        check_notes(updated, set(archived))
    except NotesError as problem:
        raise Stop(str(problem)) from None
    asker.say(f"\nNote from Wausau Pilot & Review, {entry['date']}\n  \"{entry['text']}\"\n")
    asker.confirm()
    write_json(path, updated)
    return facility, entry


def parser():
    top = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    kinds = top.add_subparsers(dest="kind", required=True)
    for kind, default in (("reply", DEFAULT_REPLIES), ("note", DEFAULT_NOTES)):
        p = kinds.add_parser(kind)
        p.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
        p.add_argument("--file", type=Path, default=default, help="the JSON file to add to")
        p.add_argument("--restaurant", help="part of the name, or the Facility ID")
        p.add_argument("--text")
        p.add_argument("--text-file", type=Path)
        p.add_argument("--yes", action="store_true", help="do not ask before writing")
        if kind == "reply":
            p.add_argument("--about", help="YYYY-MM-DD of the inspection it answers")
            p.add_argument("--received", help="YYYY-MM-DD")
            p.add_argument("--from", dest="sender", help="full name, role")
            p.add_argument("--confirmed", help="how the sender was confirmed")
        else:
            p.add_argument("--date", help="YYYY-MM-DD")
    return top


def main(argv=None, ask=input, say=print):
    args = parser().parse_args(argv)
    asker = Asker(args, ask, say)
    add = add_reply if args.kind == "reply" else add_note
    try:
        facility, _ = add(asker, load_all(args.archive), args.file, date.today().isoformat())
    except Stop as problem:
        sys.exit(f"Nothing written: {problem}")
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nNothing written.")
    say(f"Added to {args.file} for {facility['name']}. It appears after the next build:\n"
        f"  python -m build.build_public")


if __name__ == "__main__":
    main()
