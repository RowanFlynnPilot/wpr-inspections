"""Editor's notes: dated text WPR attaches to one record (pure, plus a loader).

    editorial/notes.json
    {
      "RMEH-XXXXXX": [
        {"date": "2026-12-01", "text": "One or two plain sentences."}
      ]
    }

A note is WPR's own words, shown on the record under a label that says so.
It never changes the county's record or the status. Use it for a correction,
a clarification, or what an owner told the newsroom.

One correct path: a note for a Facility ID that is not in the archive, a bad
date, empty text or an unexpected field raises, and nothing is published.
"""

import json
from datetime import date
from pathlib import Path

DEFAULT_NOTES = Path(__file__).resolve().parent.parent / "editorial" / "notes.json"


class NotesError(Exception):
    """The notes file has an entry the build will not publish."""


def check_notes(notes, facility_ids):
    """Pure: return notes as {facility_id: [note, ...]}, newest first, or raise."""
    if not isinstance(notes, dict):
        raise NotesError("notes file must be an object keyed by Facility ID")
    checked = {}
    for facility_id, entries in notes.items():
        if facility_id not in facility_ids:
            raise NotesError(f"note for {facility_id!r}, which is not in the archive")
        if not isinstance(entries, list) or not entries:
            raise NotesError(f"{facility_id}: expected a non-empty list of notes")
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"date", "text"}:
                raise NotesError(f"{facility_id}: each note needs exactly 'date' and 'text'")
            try:
                date.fromisoformat(entry["date"])
            except (TypeError, ValueError):
                raise NotesError(f"{facility_id}: date {entry['date']!r} is not YYYY-MM-DD") from None
            if not isinstance(entry["text"], str) or not entry["text"].strip():
                raise NotesError(f"{facility_id}: note dated {entry['date']} has no text")
        checked[facility_id] = sorted(
            ({"date": e["date"], "text": e["text"].strip()} for e in entries),
            key=lambda e: e["date"], reverse=True)
    return checked


def load_notes(path, facility_ids):
    return check_notes(json.loads(Path(path).read_text(encoding="utf-8")), facility_ids)
