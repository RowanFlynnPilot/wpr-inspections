"""Inspection -> status. Pure functions, no I/O, no wording.

Status comes from a facility's most recent Routine inspection and uses only
the labels the county recorded: category, REPEAT, CORRECTED DURING
INSPECTION and "Re-inspection required". Nothing here scores or ranks.
"""

from build.config import FOLLOW_UP_MODE

CLEAN = "CLEAN"
CORE_ONLY = "CORE_ONLY"
PF_ONLY = "PF_ONLY"
PRIORITY_CORRECTED = "PRIORITY_CORRECTED"
PRIORITY_FOLLOWUP = "PRIORITY_FOLLOWUP"

# Follow Up outcomes (see DECISIONS.md, "How a Follow Up changes status").
FOLLOWUP_CLEAR = "CLEAR"                      # nothing under Observed violations
FOLLOWUP_NO_PRIORITY = "NO_PRIORITY"          # items observed, none Priority
FOLLOWUP_PRIORITY_PRESENT = "PRIORITY_PRESENT"  # a Priority item observed


def of_category(inspection, category):
    return [v for v in inspection["violations"] if v["category"] == category]


def classify(inspection):
    """One enum value for one inspection."""
    priority = of_category(inspection, "Priority")
    if priority:
        all_corrected = all(v["corrected_during_inspection"] for v in priority)
        if all_corrected and not inspection["reinspection_required"]:
            return PRIORITY_CORRECTED
        return PRIORITY_FOLLOWUP
    if inspection["reinspection_required"]:
        return PRIORITY_FOLLOWUP
    if of_category(inspection, "Priority Foundation"):
        return PF_ONLY
    if inspection["violations"]:
        return CORE_ONLY
    return CLEAN


def has_repeat_priority(inspection):
    return any(v["repeat"] for v in of_category(inspection, "Priority"))


def routines(facility, as_of=None):
    """This Facility ID's Routine inspections, newest first."""
    found = [i for i in facility["inspections"]
             if i["type"] == "Routine" and (as_of is None or i["date"] <= as_of)]
    return sorted(found, key=lambda i: i["date"], reverse=True)


def clean_streak(facility, as_of=None):
    """Consecutive most-recent Routine inspections with no Priority item."""
    streak = 0
    for inspection in routines(facility, as_of):
        if of_category(inspection, "Priority"):
            break
        streak += 1
    return streak


def follow_up_after(facility, routine):
    """The latest Follow Up dated after this Routine, with its outcome, or None."""
    if FOLLOW_UP_MODE == "ignore":
        return None
    if FOLLOW_UP_MODE != "annotate":
        raise ValueError(f"unknown FOLLOW_UP_MODE {FOLLOW_UP_MODE!r}")
    later = [i for i in facility["inspections"]
             if i["type"] == "Follow Up" and i["date"] > routine["date"]]
    if not later:
        return None
    latest = max(later, key=lambda i: i["date"])
    if of_category(latest, "Priority"):
        outcome = FOLLOWUP_PRIORITY_PRESENT
    elif latest["violations"]:
        outcome = FOLLOWUP_NO_PRIORITY
    else:
        outcome = FOLLOWUP_CLEAR
    return {"date": latest["date"], "outcome": outcome,
            "reinspection_required": latest["reinspection_required"]}


def shared_correct_by(violations):
    """The one correct-by date every item carries, or None."""
    dates = {v["correct_by"] for v in violations}
    return dates.pop() if len(dates) == 1 else None


def facility_status(facility):
    """Status for the lookup, or None if this Facility ID has no Routine yet."""
    recent = routines(facility)
    if not recent:
        return None
    routine = recent[0]
    priority = of_category(routine, "Priority")
    foundation = of_category(routine, "Priority Foundation")
    return {
        "status": classify(routine),
        "date": routine["date"],
        "priority": len(priority),
        "priority_foundation": len(foundation),
        "core": len(of_category(routine, "Core")),
        "priority_corrected": sum(1 for v in priority if v["corrected_during_inspection"]),
        "foundation_corrected": sum(1 for v in foundation if v["corrected_during_inspection"]),
        "foundation_correct_by": shared_correct_by(foundation) if foundation else None,
        "reinspection_required": routine["reinspection_required"],
        "has_repeat_priority": has_repeat_priority(routine),
        "clean_streak": clean_streak(facility),
        "follow_up": follow_up_after(facility, routine),
    }
