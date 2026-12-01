"""The embed at the size of the real list: about 400 restaurants, 40 months.

The demo archive has nine facilities, so it cannot show whether the list,
the A-Z bar, search and the glance panel hold up at county scale. This test
generates an obviously synthetic archive ("ALDER TEST KITCHEN 001"), builds
the public data from it into a copy of web/dist, and drives that copy.
Nothing here is deployed.
"""

import functools
import json
import random
import shutil
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

from build.build_month import main as build_months
from build.build_public import build
from scraper.archive import write_facility
from tests.test_embed_accessibility import AXE, audit
from tests.test_embed_browser import DIST, _demo_build_present, _Quiet, browser  # noqa: F401

pytestmark = pytest.mark.skipif(not _demo_build_present(), reason="web/dist is not a demo build")

WORDS = ["ALDER", "BIRCH", "CEDAR", "DOGWOOD", "ELM", "FIR", "GINKGO", "HAZEL", "IRONWOOD",
         "JUNIPER", "KATSURA", "LARCH", "MAPLE", "NANNYBERRY", "OAK", "PINE", "QUINCE",
         "REDBUD", "SPRUCE", "TAMARACK", "UMBRELLA", "VIBURNUM", "WILLOW", "XYLOSMA", "YEW", "ZELKOVA"]
TOWNS = ["WAUSAU", "WESTON", "SCHOFIELD", "ROTHSCHILD", "MOSINEE", "MARATHON", "ATHENS", "EDGAR"]
RULES = [("8", "2-301.14", "WHEN TO WASH", "Priority"),
         ("22", "3-501.16 (A) (2) AND (B)", "TCS FOOD - COLD HOLDING", "Priority"),
         ("15", "3-302.11 (A) (1)", "PACKAGED AND UNPACKAGED FOOD - SEPARATION", "Priority"),
         ("16", "4-501.114 (A)", "CHEMICAL SANITIZER - CONCENTRATION", "Priority"),
         ("10", "6-301.11", "HANDWASHING CLEANSER - AVAILABILITY", "Priority Foundation"),
         ("48", "4-302.14", "SANITIZING SOLUTIONS - TESTING DEVICES", "Priority Foundation"),
         ("49", "4-601.11 (C)", "NON-FOOD CONTACT SURFACES - CLEAN", "Core"),
         ("55", "6-501.11", "REPAIRING - PREMISES", "Core"),
         ("38", "6-202.15 (A) (3)", "OUTER OPENINGS - PROTECTED", "Core")]
FACILITIES = 430   # 400 plain Serving Meals in scope, 30 Transient out of scope


def synthetic_facility(n, rng):
    transient = n >= 400
    inspections = []
    for year in rng.sample([2023, 2024, 2025, 2026], rng.randint(1, 4)):
        violations = []
        for item, code, title, category in rng.sample(RULES, rng.choice([0, 0, 1, 2, 3, 5])):
            violations.append({
                "item": item, "code": code, "title": title, "category": category,
                "repeat": rng.random() < 0.15,
                "corrected_during_inspection": rng.random() < 0.6,
                "observation": "Synthetic observation text for a scale test. " * rng.randint(1, 4),
                "correction": "Synthetic correction text.", "correct_by": None})
        inspections.append({
            "date": f"{year}-{rng.randint(1, 11):02d}-{rng.randint(1, 28):02d}",
            "type": "Routine", "complexity": rng.choice(["Simple", "Moderate", "Complex"]),
            "reinspection_required": rng.random() < 0.08, "source_id": f"{n:04d}{year}".rjust(32, "E"),
            "corrected_violations": [], "violations": violations})
    name = f"{WORDS[n % len(WORDS)]} TEST KITCHEN {n:03d}"
    if n == 7:   # the longest kind of name the county list holds, plus one unbroken run
        name = "HAZEL TEST KITCHEN 007 AND BANQUET HALL AT THE SYNTHETICVILLEFAIRGROUNDSEXPOSITIONCENTER"
    return {
        "facility_id": f"TEST-{n:06d}", "name": name,
        "address": f"{100 + n * 7} SYNTHETIC AV, {TOWNS[n % len(TOWNS)]} WI 54400",
        "type": "Retail Food - Serving Meals" + (", Transient" if transient else ""),
        "status": "Permitted", "phone": "", "source_id": f"{n:04d}".rjust(32, "F"),
        "first_seen": "2026-11-30", "last_seen": "2026-11-30",
        "inspections": sorted(inspections, key=lambda i: i["date"])}


@pytest.fixture(scope="module")
def scale_site(tmp_path_factory):
    root = tmp_path_factory.mktemp("scale")
    rng = random.Random(20261130)
    for n in range(FACILITIES):
        write_facility(root / "archive", synthetic_facility(n, rng))
    dist = root / "dist"
    shutil.copytree(DIST, dist, ignore=shutil.ignore_patterns("data"))
    assert build(root / "archive", dist / "data", "2026-11-30", demo=True) == 400
    build_months(["--all", "--archive", str(root / "archive"), "--out", str(dist / "data")])

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(dist)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/", dist
    server.shutdown()


def open_page(browser, url, width=1280, height=900):  # noqa: F811
    context = browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()
    page.goto(url)
    page.wait_for_selector(".result")
    return context, page


def test_index_stays_small_enough_to_load_fast(scale_site):
    _, dist = scale_site
    size = (dist / "data" / "index.json").stat().st_size
    assert size < 350_000, f"index.json is {size:,} bytes for 400 facilities"
    months = json.loads((dist / "data" / "month" / "index.json").read_text("utf-8"))["months"]
    assert len(months) > 30


def test_list_draws_sixty_at_a_time_in_order(browser, scale_site):  # noqa: F811
    context, page = open_page(browser, scale_site[0])
    assert page.locator(".count").inner_text() == "400 of 400 restaurants, A to Z"
    assert page.locator(".result").count() == 60
    page.get_by_role("button", name="Show the next 60").click()
    assert page.locator(".result").count() == 120
    listed = page.locator(".result-name").all_inner_texts()
    assert listed == sorted(listed, key=str.casefold)
    context.close()


def test_letter_bar_covers_the_alphabet_and_narrows(browser, scale_site):  # noqa: F811
    context, page = open_page(browser, scale_site[0])
    bar = page.get_by_role("group", name="Jump to names starting with")
    assert bar.get_by_role("button").count() == 26
    bar.get_by_role("button", name="Names starting with Z").click()
    found = page.locator(".result-name").all_inner_texts()
    assert found and all(name.startswith("ZELKOVA") for name in found)
    assert page.locator(".count").inner_text().endswith("of 400 restaurants, A to Z")
    context.close()


def test_search_answers_within_a_keystroke(browser, scale_site):  # noqa: F811
    context, page = open_page(browser, scale_site[0])
    started = time.perf_counter()
    page.fill("#q", "maple weston")
    page.wait_for_function("!document.querySelector('.count').innerText.startsWith('400 of')")
    elapsed = time.perf_counter() - started
    assert elapsed < 1.0, f"search took {elapsed:.2f}s"
    for row in page.locator(".result").all():
        text = row.inner_text()
        assert "MAPLE" in text and "WESTON" in text
    context.close()


def test_long_names_never_push_a_phone_sideways(browser, scale_site):  # noqa: F811
    context, page = open_page(browser, scale_site[0], 375, 812)
    overflow = "document.documentElement.scrollWidth - window.innerWidth"
    page.fill("#q", "banquet")
    assert page.locator(".result").count() == 1
    assert page.evaluate(overflow) <= 0
    page.locator(".result").click()
    page.wait_for_selector(".head h2")
    assert page.evaluate(overflow) <= 0
    context.close()


def test_glance_steps_through_years_of_months(browser, scale_site):  # noqa: F811
    context, page = open_page(browser, scale_site[0])
    page.locator(".glance-number").wait_for()
    assert page.locator(".cited li").count() <= 5
    first = page.locator(".glance h2").inner_text()
    for _ in range(12):
        page.get_by_role("button", name="Earlier month").click()
    page.wait_for_function(f"document.querySelector('.glance h2').innerText !== {first!r}")
    assert page.locator(".glance h2").inner_text().split()[-1] < first.split()[-1]
    context.close()


@pytest.mark.skipif(not AXE.exists(), reason="needs web/node_modules/axe-core")
def test_accessible_at_scale_on_a_phone(browser, scale_site):  # noqa: F811
    context, page = open_page(browser, scale_site[0], 375, 812)
    page.locator(".glance-number").wait_for()
    audit(page)
    context.close()
