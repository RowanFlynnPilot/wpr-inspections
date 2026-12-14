"""Replies from a restaurant: its own words, shown beside its record.

    editorial/replies.json
    {
      "RMEH-XXXXXX": [
        {
          "about": "2026-11-12",
          "received": "2026-11-20",
          "from": "Full name, owner",
          "confirmed": "How WPR confirmed the writer speaks for the restaurant",
          "text": "What the restaurant wants readers to know."
        }
      ]
    }

A reply is the restaurant's words, not WPR's and not the county's. It is
shown under a label that says so and never changes the record or the status.
An editor adds each one by hand; nothing reaches the page on its own.

- `about` is the date of the inspection the reply answers. It must be an
  inspection stored under this Facility ID, so a reply never attaches to a
  previous license at the same address.
- `from` names a person and their role. No unnamed replies.
- `confirmed` is WPR's note on how it checked who sent the reply. It is
  required and is never published.
- `text` is at most REPLY_MAX_WORDS words.

One correct path: anything else raises, and nothing is published.
"""

import json
from datetime import date
from pathlib import Path

from build.config import REPLY_MAX_WORDS

DEFAULT_REPLIES = Path(__file__).resolve().parent.parent / "editorial" / "replies.json"
FIELDS = {"about", "received", "from", "confirmed", "text"}


class RepliesError(Exception):
    """The replies file has an entry the build will not publish."""


def _day(facility_id, name, value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise RepliesError(f"{facility_id}: {name} {value!r} is not YYYY-MM-DD") from None


def check_replies(replies, inspection_dates):
    """Pure. `inspection_dates` is {facility_id: set of stored inspection dates}.

    Returns {facility_id: [public reply, ...]}, newest first, or raises.
    """
    if not isinstance(replies, dict):
        raise RepliesError("replies file must be an object keyed by Facility ID")
    checked = {}
    for facility_id, entries in replies.items():
        if facility_id not in inspection_dates:
            raise RepliesError(f"reply for {facility_id!r}, which is not in the archive")
        if not isinstance(entries, list) or not entries:
            raise RepliesError(f"{facility_id}: expected a non-empty list of replies")
        public = []
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != FIELDS:
                raise RepliesError(f"{facility_id}: each reply needs exactly {sorted(FIELDS)}")
            for name in ("from", "confirmed", "text"):
                if not isinstance(entry[name], str) or not entry[name].strip():
                    raise RepliesError(f"{facility_id}: reply has no {name!r}")
            about = _day(facility_id, "about", entry["about"])
            received = _day(facility_id, "received", entry["received"])
            if entry["about"] not in inspection_dates[facility_id]:
                raise RepliesError(
                    f"{facility_id}: no inspection dated {entry['about']} is stored for this Facility ID")
            if received < about:
                raise RepliesError(f"{facility_id}: reply received {entry['received']}, before the inspection it answers")
            words = len(entry["text"].split())
            if words > REPLY_MAX_WORDS:
                raise RepliesError(f"{facility_id}: reply is {words} words; the limit is {REPLY_MAX_WORDS}")
            # `confirmed` stays in the newsroom's file.
            public.append({"about": entry["about"], "received": entry["received"],
                           "from": entry["from"].strip(), "text": entry["text"].strip()})
        checked[facility_id] = sorted(public, key=lambda r: (r["received"], r["about"]), reverse=True)
    return checked


def load_replies(path, archived):
    dates = {fid: {i["date"] for i in f["inspections"]} for fid, f in archived.items()}
    return check_replies(json.loads(Path(path).read_text(encoding="utf-8")), dates)
