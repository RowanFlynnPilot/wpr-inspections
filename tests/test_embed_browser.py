"""Drive the built embed in a real browser, on the invented demo data.

Needs web/dist built from the demo archive:

    python -m build.build_public --archive tests/fixtures/demo_archive --demo
    npm --prefix web run build

Skipped when web/dist is missing or holds other data, so `pytest tests`
still passes on a fresh checkout. CI builds first, then runs it.
"""

import functools
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest

from tests.conftest import ROOT

DIST = ROOT / "web" / "dist"


def _demo_build_present():
    meta = DIST / "data" / "meta.json"
    return meta.exists() and json.loads(meta.read_text("utf-8")).get("demo") is True


pytestmark = pytest.mark.skipif(not _demo_build_present(),
                                reason="web/dist is not a demo build")


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(DIST)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser, site):
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = context.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(site)
    pg.wait_for_selector(".result")
    yield pg
    context.close()
    assert errors == []


def names(page):
    return page.locator(".result-name").all_inner_texts()


def test_opens_alphabetical_with_nothing_selected(page):
    assert page.locator(".count").inner_text() == "8 of 8 restaurants, A to Z"
    listed = names(page)
    assert listed == sorted(listed, key=str.casefold)
    assert page.locator(".detail h2").inner_text() == "Choose a restaurant"
    assert page.locator(".result[aria-pressed=true]").count() == 0
    assert "invented" in page.locator(".demo-banner").inner_text()


def test_every_result_row_shows_its_inspection_date(page):
    rows = page.locator(".result")
    for i in range(rows.count()):
        text = rows.nth(i).inner_text()
        assert "Inspected " in text or "No routine inspection on record yet." in text


def test_out_of_scope_types_are_not_listed(page):
    assert "Sample County Fair Corn Stand" not in names(page)


def test_search_narrows_without_reordering(page):
    page.fill("#q", "120 sample")
    assert names(page) == ["Larkspur Cafe"]
    page.fill("#q", "halvorsens")
    assert names(page) == ["Halvorsen's Supper Club"]
    page.fill("#q", "wausau")
    assert names(page) == ["Juniper Street Bakery", "Larkspur Cafe", "Riverbend Noodle House"]
    page.fill("#q", "zzz")
    assert page.locator(".results .notice").inner_text().startswith("No restaurant matches")


def test_selecting_a_record_shows_status_with_its_date(page):
    page.get_by_role("button", name="Maple Fork Diner").click()
    assert page.locator(".head h2").inner_text() == "Maple Fork Diner"
    assert page.locator(".status-label").inner_text().upper() == \
        "MOST RECENT ROUTINE INSPECTION · SEPT. 22, 2026"
    assert page.locator(".status-sentence").inner_text() == \
        "One priority violation, corrected during the inspection."
    assert page.url.endswith("#DEMO-MAPLE4")
    # Core items stay collapsed until asked for.
    toggle = page.get_by_role("button", name="Show facilities and maintenance (2 items)")
    assert not page.locator(".core ul").is_visible()
    toggle.click()
    assert page.locator(".core ul").is_visible()
    assert page.locator(".core li").count() == 2


def test_printed_record_is_complete_without_the_controls(page, site):
    page.goto(site + "#DEMO-MAPLE4")
    page.reload()
    page.wait_for_selector(".head h2")
    page.emulate_media(media="print")
    assert page.locator(".core ul").is_visible()          # collapsed on screen, printed in full
    assert page.locator(".core li").count() == 2
    for hidden in (".search-col", ".actions", ".core .toggle", ".history-toggle"):
        assert not page.locator(hidden).first.is_visible()
    assert page.locator(".status-sentence").is_visible()
    assert page.locator("footer").is_visible()


def test_deep_link_and_history_details(page, site):
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".head h2")
    assert page.locator(".status-sentence").inner_text() == (
        "One priority violation was found Oct. 6. "
        "A follow-up inspection Oct. 27 found it corrected.")
    assert "Found corrected at follow-up, Oct. 27" in page.locator(".items").inner_text()
    page.get_by_role("button", name="Show details for Oct. 27, 2026 · Follow-up").click()
    assert "Earlier items the inspector found corrected at this visit" in \
        page.locator(".history-detail").inner_text()


def test_streak_label_only_at_the_threshold(page, site):
    page.goto(site + "#DEMO-LARKS3")
    page.reload()
    page.wait_for_selector(".head h2")
    assert page.locator(".streak").inner_text() == \
        "3 routine inspections in a row with no priority violations"
    page.goto(site + "#DEMO-PINES6")
    page.wait_for_function("document.querySelector('.head h2')?.innerText === 'Three Pines Tavern'")
    assert page.locator(".streak").count() == 0


def test_unknown_link_explains_itself(page, site):
    page.goto(site + "#RMEH-GONE00")
    page.reload()
    page.wait_for_selector(".result")
    assert page.locator(".detail h2").inner_text() == "That record is not in the lookup"


def test_phone_width_shows_list_or_record_and_never_scrolls_sideways(browser, site):
    context = browser.new_context(viewport={"width": 375, "height": 812})
    page = context.new_page()
    page.goto(site)
    page.wait_for_selector(".result")
    overflow = "document.documentElement.scrollWidth - window.innerWidth"
    assert page.evaluate(overflow) <= 0
    assert not page.locator(".empty").is_visible()

    page.get_by_role("button", name="Halvorsen's Supper Club").click()
    page.wait_for_selector(".head h2")
    assert not page.locator(".search-col").is_visible()
    assert page.evaluate(overflow) <= 0
    page.get_by_role("button", name="Show details for Nov. 12, 2026 · Routine").click()
    assert page.evaluate(overflow) <= 0

    page.get_by_role("button", name="Back to search").click()
    assert page.locator(".search-col").is_visible()
    page.wait_for_function("document.activeElement.id === 'q'", timeout=3000)
    context.close()


def test_letter_bar_narrows_and_combines_with_search(page):
    bar = page.get_by_role("group", name="Jump to names starting with")
    assert bar.get_by_role("button").all_inner_texts() == ["B", "C", "H", "J", "L", "M", "R", "T"]
    bar.get_by_role("button", name="Names starting with L").click()
    assert names(page) == ["Larkspur Cafe"]
    assert page.locator(".count").inner_text() == "1 of 8 restaurants, A to Z"
    page.fill("#q", "marathon")
    assert names(page) == []
    page.get_by_role("button", name="Clear the search").click()
    assert len(names(page)) == 8
    assert bar.locator("[aria-pressed=true]").count() == 0


def test_typed_words_are_marked_without_changing_the_text(page):
    page.fill("#q", "noodle wausau")
    row = page.locator(".result").first
    assert row.locator("mark").all_inner_texts() == ["Noodle", "Wausau"]
    assert row.locator(".result-name").inner_text() == "Riverbend Noodle House"


def test_keyboard_walks_the_list_and_opens_a_record(page):
    page.focus("#q")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    assert page.evaluate("document.activeElement.querySelector('.result-name').innerText") \
        == "Cedar Lane Grill"
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowUp")
    assert page.evaluate("document.activeElement.id") == "q"

    page.keyboard.type("larks")
    page.keyboard.press("Enter")          # one match: Enter opens it
    page.wait_for_selector(".head h2")
    assert page.locator(".head h2").inner_text() == "Larkspur Cafe"
    assert page.title().startswith("Larkspur Cafe | ")

    page.focus("#q")
    page.keyboard.press("Escape")
    assert page.input_value("#q") == ""


def test_embedded_record_comes_into_view_when_opened_from_far_down_the_list(browser, site):
    context = browser.new_context(viewport={"width": 390, "height": 700})
    page = context.new_page()
    page.goto(site + "embed-test.html")
    frame = page.frame_locator("iframe")
    last = frame.get_by_role("button", name="Three Pines Tavern")
    last.scroll_into_view_if_needed()
    assert page.evaluate("document.querySelector('iframe').getBoundingClientRect().top") < -300
    last.click()
    frame.locator(".head h2").wait_for()
    page.wait_for_function(
        "Math.abs(document.querySelector('iframe').getBoundingClientRect().top) < 4")
    context.close()


def test_one_line_embed_fits_its_content_both_ways(browser, site):
    context = browser.new_context(viewport={"width": 900, "height": 800})
    page = context.new_page()
    page.goto(site + "embed-test.html")
    frame = page.frame_locator("iframe")
    frame.locator(".result").first.wait_for()
    fits = """() => {
        const f = document.querySelector('iframe');
        const inner = f.contentDocument.body.getBoundingClientRect().height;
        return Math.abs(f.getBoundingClientRect().height - inner) <= 2 ? inner : 0;
    }"""
    listing = page.wait_for_function(fits).json_value()

    frame.get_by_role("button", name="Juniper Street Bakery").click()   # a short record
    frame.locator(".head h2").wait_for()
    record = page.wait_for_function(
        f"(() => {{ const h = ({fits})(); return h > 0 && h < {listing} - 200 ? h : 0 }})()"
    ).json_value()

    # Back to the long list: the frame must grow again (web fonts may shift it a little).
    frame.get_by_role("button", name="Back to search").click()
    page.wait_for_function(f"({fits})() > {record} + 200")
    context.close()


def test_page_offers_no_sort_and_no_scoring_words(page):
    assert page.locator("select, [role=combobox], th[aria-sort]").count() == 0
    body = page.locator(".columns").inner_text().lower()
    for word in ("score", "grade", "rank", "worst", "rating:"):
        assert word not in body
