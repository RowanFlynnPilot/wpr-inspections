"""Write tests/fixtures/demo_archive/: INVENTED facilities in the archive format.

Every name, address and inspection here is made up (the first six mirror the
lookup mock-up). Used by the build tests and by the labelled demo build of
the embed. Never copy these files into archive/.

    python tests/fixtures/make_demo_archive.py
"""

import json
from pathlib import Path

OUT = Path(__file__).parent / "demo_archive"
SERVING = "Retail Food - Serving Meals"


def v(item, code, title, category, observation, correction,
      repeat=False, corrected=False, correct_by=None):
    return {"item": item, "code": code, "title": title, "category": category,
            "repeat": repeat, "corrected_during_inspection": corrected,
            "observation": observation, "correction": correction, "correct_by": correct_by}


def insp(day, kind, complexity, violations=(), corrected=(), reinspect=False):
    return {"date": day, "type": kind, "complexity": complexity,
            "reinspection_required": reinspect,
            "source_id": f"{abs(hash((day, kind))) % 16**8:08X}".rjust(32, "D"),
            "corrected_violations": list(corrected), "violations": list(violations)}


def core(item, code, title, observation):
    return v(item, code, title, "Core", observation, "Repair or clean as needed.")


COLD = v("22", "3-501.16 (A) (2) AND (B)", "TCS FOOD - COLD HOLDING", "Priority",
         "Cut melon and cooked pasta in the salad bar measured 47 F. Staff moved both "
         "to the walk-in cooler.",
         "Hold cold TCS food at 41 F or below.", repeat=True, corrected=True)
COLD_FIRST = dict(COLD, repeat=False,
                  observation="Sliced tomatoes on the prep line measured 45 F. Staff "
                              "discarded them.")
SOAP = v("10", "6-301.11", "HANDWASHING CLEANSER - AVAILABILITY", "Priority Foundation",
         "The soap dispenser at the kitchen handwashing sink was empty. Staff refilled it.",
         "Provide soap at every handwashing sink.", corrected=True)
STRIPS = v("48", "4-302.14", "SANITIZING SOLUTIONS - TESTING DEVICES", "Priority Foundation",
           "No test kit was available to check the strength of the sanitizing solution.",
           "Provide a test kit for the sanitizer in use.", correct_by="2026-09-01")
EGGS = v("15", "3-302.11 (A) (1)", "PACKAGED AND UNPACKAGED FOOD - SEPARATION", "Priority",
         "A flat of shell eggs sat on the shelf above uncovered sliced cheese in the "
         "reach-in cooler. Staff moved the eggs to the bottom shelf.",
         "Store raw animal food below ready-to-eat food.", corrected=True)
DISH = v("16", "4-501.114 (A)", "CHEMICAL SANITIZER - CONCENTRATION", "Priority",
         "The dish machine's sanitizer measured 0 ppm. Staff switched to the "
         "three-compartment sink until the machine was serviced.",
         "Service the dish machine so it sanitizes.", correct_by="2026-10-20")
HANDS = v("8", "2-301.14", "WHEN TO WASH", "Priority",
          "A cook handled raw chicken, then assembled a sandwich without washing hands.",
          "Wash hands between raw and ready-to-eat tasks.", correct_by="2026-11-10")
TILE = core("55", "6-501.11", "REPAIRING - PREMISES", "Floor tiles cracked near the dish machine.")
FAN = core("49", "4-601.11 (C)", "NON-FOOD CONTACT SURFACES - CLEAN",
           "Dust buildup on the fan guard in the walk-in cooler.")
CEILING = core("55", "6-501.11", "REPAIRING - PREMISES",
               "A ceiling tile above dry storage is water-stained.")
LIGHT = core("57", "6-202.11", "LIGHT BULBS - PROTECTIVE SHIELDING",
             "Light shield missing over the prep line.")
DOOR = core("38", "6-202.15 (A) (3)", "OUTER OPENINGS - PROTECTED",
            "Back door does not close tightly at the bottom.")
MOP = core("56", "6-501.16", "DRYING MOPS", "Mop stored in the bucket between uses.")

FACILITIES = [
    ("DEMO-HERON1", "Blue Heron Lunch Counter", "48 Sample Ave, Mosinee", SERVING, [
        insp("2026-08-18", "Routine", "Simple", [STRIPS]),
        insp("2025-07-09", "Routine", "Simple"),
    ]),
    ("DEMO-HALVO2", "Halvorsen's Supper Club", "9100 Sample Rd, Marathon", SERVING, [
        insp("2026-11-12", "Routine", "Complex", [COLD, SOAP, TILE]),
        insp("2025-10-30", "Routine", "Complex", [COLD_FIRST, TILE, FAN]),
        insp("2024-09-17", "Routine", "Complex", [FAN]),
    ]),
    ("DEMO-LARKS3", "Larkspur Cafe", "120 Sample St, Wausau", SERVING, [
        insp("2026-10-14", "Routine", "Moderate"),
        insp("2025-09-30", "Routine", "Moderate", [LIGHT]),
        insp("2024-08-21", "Routine", "Moderate"),
    ]),
    ("DEMO-MAPLE4", "Maple Fork Diner", "305 Sample Blvd, Weston", SERVING, [
        insp("2026-09-22", "Routine", "Moderate", [EGGS, FAN, CEILING]),
        insp("2025-08-12", "Routine", "Moderate", [CEILING]),
    ]),
    ("DEMO-RIVER5", "Riverbend Noodle House", "77 Sample Ct, Wausau", SERVING, [
        insp("2026-10-27", "Follow Up", "Complex", [], corrected=[DISH]),
        insp("2026-10-06", "Routine", "Complex", [DISH, LIGHT], reinspect=True),
        insp("2025-09-03", "Routine", "Complex"),
    ]),
    ("DEMO-PINES6", "Three Pines Tavern", "2210 Sample Hwy, Athens", SERVING, [
        insp("2026-11-05", "Routine", "Simple", [DOOR, MOP]),
        insp("2025-10-02", "Routine", "Simple", [dict(STRIPS, correct_by=None)]),
    ]),
    # Cases the mock-up does not show.
    ("DEMO-CEDAR7", "Cedar Lane Grill", "15 Sample Pkwy, Rothschild", SERVING, [
        insp("2026-11-17", "Follow Up", "Complex", [HANDS], reinspect=True),
        insp("2026-11-03", "Routine", "Complex", [HANDS, MOP], reinspect=True),
    ]),
    ("DEMO-JUNIP8", "Juniper Street Bakery", "9 Sample Ln, Wausau", SERVING, [
        insp("2026-11-20", "Pre-inspection", "Moderate"),
    ]),
    ("DEMO-FAIRS9", "Sample County Fair Corn Stand", "Fairgrounds, Wausau",
     SERVING + ", Transient", [
        insp("2026-08-05", "Routine", "Simple", [dict(EGGS, corrected_during_inspection=False)]),
    ]),
]


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    for n, (fid, name, address, ftype, inspections) in enumerate(FACILITIES):
        for i, inspection in enumerate(inspections):
            inspection["source_id"] = f"{n:02d}{i:02d}".rjust(32, "D")
            # Pretend November's reports arrived in a later run than the backfill.
            inspection["archived_on"] = "2026-11-30" if inspection["date"] >= "2026-11-01" else "2026-11-23"
        facility = {
            "facility_id": fid, "name": name, "address": address, "type": ftype,
            "status": "Permitted", "phone": "", "source_id": f"{n:02d}".rjust(32, "F"),
            "first_seen": "2026-11-30", "last_seen": "2026-11-30",
            "inspections": sorted(inspections, key=lambda i: (i["date"], i["type"])),
        }
        (OUT / f"{fid}.json").write_text(
            json.dumps(facility, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {len(FACILITIES)} invented facilities to {OUT}")


if __name__ == "__main__":
    main()
