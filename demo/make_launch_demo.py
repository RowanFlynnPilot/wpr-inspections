"""Write an INVENTED archive the size of a first launch: about 40 restaurants.

The nine hand-written facilities in tests/fixtures/demo_archive stay exactly
as they are (the tests pin them). This adds 32 generated ones so the public
demo shows what a reader would meet at launch: a list long enough to need
search, town buttons that do something, two recent months with a fair number
of inspections and older months with only a few.

Every name, address and finding is made up. The same seed always writes the
same files. Never copy the output into archive/.

    python -m demo.make_launch_demo            # writes out/demo_archive/
"""

import argparse
import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "demo_archive"
DEFAULT_OUT = ROOT / "out" / "demo_archive"
SERVING = "Retail Food - Serving Meals"
SEED = 20261130

# (name, street, town, complexity). Nature words, "Sample" streets: none is a real place.
PLACES = [
    ("Aspen Hollow Pizza", "410 Sample St", "Wausau", "Moderate"),
    ("Arrowhead Lanes Grill", "1220 Sample Rd", "Schofield", "Moderate"),
    ("Birchbark Bistro", "18 Sample Ave", "Wausau", "Complex"),
    ("Bluestem Burgers", "2750 Sample Hwy", "Weston", "Moderate"),
    ("Chickadee Coffee & Bakes", "6 Sample Ct", "Wausau", "Simple"),
    ("Coneflower Cantina", "905 Sample Blvd", "Rothschild", "Complex"),
    ("Dogwood Diner", "33 Sample St", "Edgar", "Moderate"),
    ("Driftless Deli", "512 Sample Ave", "Wausau", "Simple"),
    ("Elderberry Eatery", "140 Sample Ln", "Mosinee", "Moderate"),
    ("Fiddlehead Fish Fry", "7700 Sample Rd", "Hatley", "Moderate"),
    ("Gray Jay Grill", "88 Sample Pkwy", "Weston", "Complex"),
    ("Goldenrod Gyros", "1415 Sample St", "Wausau", "Moderate"),
    ("Hemlock House Tavern", "3 Sample Rd", "Athens", "Simple"),
    ("Ironwood Smokehouse", "2020 Sample Hwy", "Mosinee", "Complex"),
    ("Jack Pine Pub", "61 Sample Ave", "Marathon", "Moderate"),
    ("Kettle Moraine Kitchen", "450 Sample Blvd", "Wausau", "Complex"),
    ("Loon Call Lodge", "9900 Sample Rd", "Hatley", "Complex"),
    ("Milkweed Cafe", "27 Sample St", "Stratford", "Simple"),
    ("Ninebark Noodles", "303 Sample Ct", "Wausau", "Moderate"),
    ("Northern Flicker Family Restaurant", "1600 Sample Pkwy", "Schofield", "Complex"),
    ("Otter Slide Bar & Grill", "5 Sample Ln", "Rothschild", "Moderate"),
    ("Prairie Smoke Barbecue", "720 Sample Hwy", "Weston", "Complex"),
    ("Quillwort Kitchen", "19 Sample Ave", "Wausau", "Moderate"),
    ("Red Osier Supper Club", "8450 Sample Rd", "Edgar", "Complex"),
    ("Sandhill Subs", "230 Sample St", "Weston", "Simple"),
    ("Sugarbush Pancake House", "1101 Sample Blvd", "Wausau", "Moderate"),
    ("Tamarack Table", "74 Sample Ct", "Wausau", "Complex"),
    ("Trillium Tea Room", "12 Sample Ln", "Stratford", "Simple"),
    ("Upland Sedge Taproom", "560 Sample Ave", "Wausau", "Simple"),
    ("Wintergreen Wok", "390 Sample Pkwy", "Rothschild", "Moderate"),
    ("Yellow Birch Bowl & Bar", "2 Sample Rd", "Marathon", "Moderate"),
    ("Zigzag Aster Ice Cream & Grill", "815 Sample St", "Mosinee", "Simple"),
]

# item, code, title, correction, [observation, what staff did (None if nothing could be done on site)]
PRIORITY = [
    ("22", "3-501.16 (A) (2) AND (B)", "TCS FOOD - COLD HOLDING", "Hold cold TCS food at 41 F or below.", [
        ("Shredded cheese and diced ham in the pizza prep cooler measured 46 F.", "Staff discarded both."),
        ("Coleslaw in the reach-in cooler by the fryers measured 48 F.", "Staff moved it to the walk-in cooler."),
        ("Half-and-half on the coffee station measured 52 F.", "Staff discarded it."),
    ]),
    ("21", "3-501.16 (A) (1)", "TCS FOOD - HOT HOLDING", "Hold hot TCS food at 135 F or above.", [
        ("Gravy in the steam table measured 118 F.", "Staff reheated it to 165 F."),
        ("Cooked rice in the warmer measured 121 F.", "Staff discarded it."),
    ]),
    ("8", "2-301.14", "WHEN TO WASH", "Wash hands between raw and ready-to-eat tasks.", [
        ("An employee cracked raw eggs, then plated toast without washing hands.", "The employee washed hands when told."),
        ("A cook wiped hands on an apron after handling raw burger patties and went on to dress buns.", None),
    ]),
    ("15", "3-302.11 (A) (1)", "PACKAGED AND UNPACKAGED FOOD - SEPARATION", "Store raw animal food below ready-to-eat food.", [
        ("Raw chicken was stored above lettuce in the walk-in cooler.", "Staff moved the chicken to the bottom shelf."),
        ("A pan of raw bacon sat on top of a covered pan of cooked potatoes.", "Staff rearranged the shelf."),
    ]),
    ("16", "4-501.114 (A)", "CHEMICAL SANITIZER - CONCENTRATION", "Keep sanitizer at the strength on its label.", [
        ("Sanitizer in the three-compartment sink measured 0 ppm.", "Staff remade the solution."),
        ("The dish machine's sanitizer measured 10 ppm chlorine.", None),
    ]),
    ("9", "3-301.11 (B)", "PREVENTING CONTAMINATION FROM HANDS", "Do not touch ready-to-eat food with bare hands.", [
        ("An employee placed pickles on sandwiches with bare hands.", "Staff discarded the sandwiches and put on gloves."),
    ]),
    ("23", "3-501.18 (A)", "READY-TO-EAT TCS FOOD - DISPOSITION", "Discard ready-to-eat TCS food past its date.", [
        ("A container of house-made ranch was dated nine days earlier.", "Staff discarded it."),
    ]),
]
FOUNDATION = [
    ("10", "6-301.11", "HANDWASHING CLEANSER - AVAILABILITY", "Provide soap at every handwashing sink.", [
        ("No soap at the bar handwashing sink.", "Staff brought a new bottle."),
    ]),
    ("10", "6-301.12", "HAND DRYING PROVISION", "Provide paper towels at every handwashing sink.", [
        ("The paper towel dispenser at the kitchen handwashing sink was empty.", "Staff refilled it."),
    ]),
    ("10", "5-205.11 (A)", "USING A HANDWASHING SINK - ACCESSIBLE", "Keep handwashing sinks clear.", [
        ("A bucket and two pans were stored in the handwashing sink by the grill.", "Staff removed them."),
    ]),
    ("48", "4-302.14", "SANITIZING SOLUTIONS - TESTING DEVICES", "Provide a test kit for the sanitizer in use.", [
        ("No test strips were available for the quaternary sanitizer.", None),
    ]),
    ("23", "3-501.17 (A)", "READY-TO-EAT TCS FOOD - DATE MARKING", "Date ready-to-eat TCS food kept more than 24 hours.", [
        ("Sliced deli turkey and cooked pasta in the reach-in cooler had no dates.", "Staff dated both."),
        ("Three containers of soup in the walk-in cooler had no dates.", None),
    ]),
    ("36", "4-204.112 (A)", "TEMPERATURE MEASURING DEVICES", "Keep a thermometer in every cooler.", [
        ("No thermometer in the bar cooler.", None),
    ]),
    ("2", "2-102.12 (A)", "CERTIFIED FOOD PROTECTION MANAGER", "Have a certified food protection manager on staff.", [
        ("The certified food protection manager's certificate expired in March.", None),
    ]),
]
CORE = [
    ("55", "6-501.11", "REPAIRING - PREMISES", [
        "A wall panel behind the dish machine has pulled away.",
        "Cove base is missing along the wall under the three-compartment sink.",
        "A floor drain cover in the kitchen is broken."]),
    ("55", "6-501.12 (A)", "CLEANING - FREQUENCY AND RESTRICTIONS", [
        "Grease and food debris on the floor under the fryers.",
        "Dust on the ceiling vents above the prep table."]),
    ("49", "4-601.11 (C)", "NON-FOOD CONTACT SURFACES - CLEAN", [
        "Residue on the door gaskets of the reach-in cooler.",
        "Buildup on the shelves under the grill."]),
    ("47", "4-501.11 (B)", "GOOD REPAIR AND PROPER ADJUSTMENT - EQUIPMENT", [
        "The gasket on the walk-in cooler door is torn.",
        "The lid of the chest freezer is cracked."]),
    ("57", "6-202.11", "LIGHT BULBS - PROTECTIVE SHIELDING", [
        "A light in the walk-in cooler has no shield."]),
    ("38", "6-202.15 (A) (3)", "OUTER OPENINGS - PROTECTED", [
        "Daylight is visible under the delivery door."]),
    ("56", "6-501.16", "DRYING MOPS", [
        "A wet mop was left in the mop sink."]),
    ("43", "3-304.12 (B)", "IN-USE UTENSILS - BETWEEN-USE STORAGE", [
        "The ice scoop was stored with its handle in the ice."]),
    ("39", "3-304.14 (B)", "WIPING CLOTHS - USE LIMITATION", [
        "Wet wiping cloths were left on the prep counter between uses."]),
    ("37", "3-302.12", "FOOD STORAGE CONTAINERS - COMMON NAME", [
        "Bulk containers of flour and sugar are not labeled."]),
]
CORE_FIX = "Repair or clean as needed."


def violation(item, code, title, category, observation, correction, repeat=False,
              corrected=False, correct_by=None):
    return {"item": item, "code": code, "title": title, "category": category,
            "repeat": repeat, "corrected_during_inspection": corrected,
            "observation": observation, "correction": correction, "correct_by": correct_by}


def pick_findings(rng, day, earlier_codes, load):
    """Findings for one routine visit. `load` 0..3 sets how many of each kind."""
    priority = rng.sample(PRIORITY, rng.choice([[0], [0, 0, 0, 1], [0, 1, 1], [1, 1, 2]][load]))
    foundation = rng.sample(FOUNDATION, rng.choice([[0], [0, 0, 1], [0, 1, 1], [1, 2]][load]))
    core = rng.sample(CORE, rng.choice([[0, 0, 1], [0, 1, 2], [1, 2, 3], [2, 3, 4]][load]))
    found = []
    for category, group in (("Priority", priority), ("Priority Foundation", foundation)):
        for item, code, title, correction, observations in group:
            observation, fix = rng.choice(observations)
            due = None if fix else (day + timedelta(days=rng.choice([7, 14, 21]))).isoformat()
            found.append(violation(item, code, title, category,
                                   f"{observation} {fix}" if fix else observation, correction,
                                   repeat=code in earlier_codes, corrected=bool(fix), correct_by=due))
    for item, code, title, observations in core:
        found.append(violation(item, code, title, "Core", rng.choice(observations), CORE_FIX,
                               repeat=code in earlier_codes and rng.random() < 0.5))
    return found


def inspection(day, kind, complexity, number, violations=(), corrected=(), reinspect=False,
               archived_on="2026-11-30"):
    return {"date": day.isoformat(), "type": kind, "complexity": complexity,
            "reinspection_required": reinspect, "source_id": f"{number:08X}".rjust(32, "C"),
            "corrected_violations": list(corrected), "violations": list(violations),
            "archived_on": archived_on}


def latest_dates(rng, count):
    """Dates of each place's newest routine visit: most in the two months before launch."""
    spread = ([date(2026, 11, d) for d in rng.sample(range(2, 25), 12)]
              + [date(2026, 10, d) for d in rng.sample(range(1, 30), 10)])
    while len(spread) < count:
        spread.append(date(2026, rng.choice([5, 6, 7, 8, 9]), rng.randint(2, 27)))
    rng.shuffle(spread)
    return spread[:count]


def facility(rng, n, place, newest):
    name, street, town, complexity = place
    fid = "DEMO-" + "".join(c for c in name.upper() if c.isalpha())[:5] + str(n % 10)
    load = rng.choice([0, 0, 1, 1, 1, 2, 2, 3])          # how much this kitchen tends to be cited
    history = rng.choice([1, 2, 2, 3, 3])
    days = sorted(newest - timedelta(days=365 * back + rng.randint(-40, 40) * (back > 0))
                  for back in range(history))
    inspections, earlier, number = [], set(), n * 100
    if history < 3 and rng.random() < 0.12:                # a newer license: starts with a pre-inspection
        inspections.append(inspection(days[0] - timedelta(days=rng.randint(200, 330)),
                                      "Pre-inspection", complexity, number))
    for day in days:
        number += 1
        found = pick_findings(rng, day, earlier, max(0, min(3, load + rng.choice([-1, 0, 0, 1]))))
        open_priority = [f for f in found if f["category"] == "Priority" and not f["corrected_during_inspection"]]
        reinspect = bool(open_priority) and rng.random() < 0.8
        inspections.append(inspection(day, "Routine", complexity, number, found, reinspect=reinspect,
                                      archived_on="2026-11-23" if day < date(2026, 11, 16) else "2026-11-30"))
        back = day + timedelta(days=rng.choice([14, 21, 28]))
        if reinspect and back <= date(2026, 11, 27):
            number += 1
            still = [dict(open_priority[0], observation="Not corrected. " + open_priority[0]["observation"],
                          correct_by=(back + timedelta(days=14)).isoformat())] if rng.random() < 0.2 else []
            fixed = [dict(f, corrected_during_inspection=False)
                     for f in found if not f["corrected_during_inspection"] and f["category"] != "Core"
                     and f["code"] not in {s["code"] for s in still}]
            inspections.append(inspection(back, "Follow Up", complexity, number, still, fixed,
                                          reinspect=bool(still)))
        earlier = {f["code"] for f in found}
    return {"facility_id": fid, "name": name, "address": f"{street}, {town}", "type": SERVING,
            "status": "Permitted", "phone": "", "source_id": f"{n:02X}".rjust(32, "E"),
            "first_seen": "2026-11-23", "last_seen": "2026-11-30",
            "inspections": sorted(inspections, key=lambda i: i["date"])}


def make(out_dir=DEFAULT_OUT):
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(FIXTURE, out_dir)
    rng = random.Random(SEED)
    newest = latest_dates(rng, len(PLACES))
    made = [facility(rng, n, place, newest[n]) for n, place in enumerate(PLACES)]
    ids = [f["facility_id"] for f in made] + [p.stem for p in FIXTURE.glob("*.json")]
    if len(set(ids)) != len(ids):
        raise ValueError("two invented facilities share an ID")
    for record in made:
        (out_dir / f"{record['facility_id']}.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    return len(ids)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    print(f"wrote {make(args.out)} invented facilities to {args.out}")


if __name__ == "__main__":
    main()
