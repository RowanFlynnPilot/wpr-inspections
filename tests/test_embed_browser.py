"""Drive the built embed in a real browser, on the invented demo data.

Needs web/dist built from the demo archive:

    python -m build.build_public --archive tests/fixtures/demo_archive --notes tests/fixtures/demo_notes.json --replies tests/fixtures/demo_replies.json --demo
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
    # net::ERR_FAILED is the request one test aborts on purpose; real script errors still fail.
    pg.on("console", lambda m: errors.append(m.text)
          if m.type == "error" and "net::ERR_FAILED" not in m.text else None)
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
    assert page.locator(".empty h2").inner_text() == "Choose a restaurant"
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
    notice = page.locator(".results .notice").first.inner_text()
    assert notice.startswith("No restaurant matches")
    assert "Food trucks" in notice and "not in this lookup" in notice   # says what is left out
    assert "Food trucks, festival stands" in page.locator("body").text_content().split("What is included.")[1][:200]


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
        "Three routine inspections in a row with no priority violations"
    page.goto(site + "#DEMO-PINES6")
    page.wait_for_function("document.querySelector('.head h2')?.innerText === 'Three Pines Tavern'")
    assert page.locator(".streak").count() == 0


def test_unknown_link_explains_itself(page, site):
    page.goto(site + "#RMEH-GONE00")
    page.reload()
    page.wait_for_selector(".result")
    assert page.locator(".empty h2").inner_text() == "That record is not in the lookup"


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

    page.get_by_role("button", name="Back to search").first.click()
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
    # The letter is what hides the match, so the page says so and offers the way out.
    assert "No restaurant matches that search under L." in page.locator(".results .notice").first.inner_text()
    page.get_by_role("button", name="Search all of Marathon County").click()
    assert bar.locator("[aria-pressed=true]").count() == 0
    assert len(names(page)) >= 1
    page.fill("#q", "zzzz")
    page.get_by_role("button", name="Clear the search").click()
    assert len(names(page)) == 8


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
    frame = page.frame_locator("iframe").first
    last = frame.get_by_role("button", name="Three Pines Tavern")
    last.scroll_into_view_if_needed()
    assert page.evaluate("document.querySelector('iframe').getBoundingClientRect().top") < -300
    last.click()
    frame.locator(".head h2").wait_for()
    page.wait_for_function(
        "Math.abs(document.querySelector('iframe').getBoundingClientRect().top) < 4")
    context.close()


def test_glance_panel_gives_county_context_and_names_no_restaurant(page):
    glance = page.locator(".glance")
    glance.locator(".glance-number").wait_for()
    assert glance.locator("h2").inner_text() == "Marathon County, November 2026"
    assert glance.locator(".glance-number").inner_text() == "40%"
    assert "2 of 5" in glance.locator(".glance-claim").inner_text()
    assert glance.locator(".cited-name").all_inner_texts() == ["When to wash hands", "Cold holding"]
    text = glance.inner_text()
    for name in names(page):
        assert name not in text

    glance.get_by_role("button", name="Earlier month").click()
    page.wait_for_function("document.querySelector('.glance h2').innerText === 'Marathon County, October 2026'")
    assert glance.locator(".glance-number").inner_text() == "67%"
    assert glance.get_by_role("button", name="Later month").is_enabled()

    # Choosing a restaurant replaces the panel with the record.
    page.get_by_role("button", name="Maple Fork Diner").click()
    page.wait_for_selector(".head h2")
    assert page.locator(".glance").count() == 0


def test_rule_note_sits_under_the_county_title_and_is_labelled(page, site):
    page.goto(site + "#DEMO-HALVO2")
    page.reload()
    page.wait_for_selector(".items .item")
    first = page.locator(".items .item").first
    assert first.locator(".item-title").inner_text() == "TCS FOOD - COLD HOLDING"   # county's, unchanged
    note = first.locator(".rule").inner_text()
    assert note.upper().startswith("WHAT THIS RULE COVERS")
    assert "135 F or above, or at 41 F or below" in note


def test_timeline_marks_every_visit_and_opens_one(page, site):
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".timeline")
    assert page.locator(".timeline-date").all_inner_texts() == ["Sept. 3, 2025", "Oct. 6, 2026", "Oct. 27, 2026"]
    assert page.locator(".timeline li .marker-follow-up").count() == 1
    page.get_by_role("button", name="Oct. 27, 2026 , Follow-up. Go to this visit.").click()
    page.wait_for_selector(".history-detail")
    assert "Earlier items the inspector found corrected at this visit" in \
        page.locator(".history-detail").inner_text()
    # A license with one visit has nothing to plot.
    page.goto(site + "#DEMO-JUNIP8")
    page.wait_for_function("document.querySelector('.head h2')?.innerText === 'Juniper Street Bakery'")
    assert page.locator(".timeline").count() == 0


def test_misspelling_offers_a_suggestion(page):
    page.fill("#q", "halverson")
    assert names(page) == []
    page.locator(".suggest").get_by_role("button", name="Halvorsen's Supper Club").click()
    assert names(page) == ["Halvorsen's Supper Club"]


def test_how_it_works_and_owner_note(page):
    how = page.locator("details.how")
    assert not how.locator("ul").is_visible()
    how.locator("summary").click()
    assert "no score, grade or ranking" in how.inner_text()
    page.get_by_role("button", name="Larkspur Cafe").click()
    page.wait_for_selector(".owner")
    link = page.locator(".owner a").get_attribute("href")
    assert link.startswith("mailto:editor@wausaupilotandreview.com?subject=Inspection%20record")


def test_story_card_shows_status_date_and_caution(browser, site):
    context = browser.new_context(viewport={"width": 700, "height": 600})
    page = context.new_page()
    page.goto(site + "?card=DEMO-RIVER5")
    page.wait_for_selector(".card .status-sentence")
    card = page.locator(".card")
    assert card.locator("h2").inner_text() == "Riverbend Noodle House"
    assert card.locator(".status-label").inner_text().upper() == \
        "MOST RECENT ROUTINE INSPECTION · OCT. 6, 2026"
    assert card.locator(".status-sentence").inner_text() == (
        "One priority violation was found Oct. 6. A follow-up inspection Oct. 27 found it corrected.")
    assert "one visit on one day" in card.inner_text()
    assert card.get_by_role("link", name="See the full record and history") \
        .get_attribute("href").endswith("#DEMO-RIVER5")
    assert page.locator("#q").count() == 0

    page.goto(site + "?card=RMEH-GONE00")
    page.wait_for_selector(".card a")
    assert "not in the lookup" in page.locator(".card").inner_text()
    context.close()


def test_trend_chart_needs_three_months_and_picks_a_month(page):
    # The demo archive's recent months: enough to draw the chart.
    page.locator(".trend-plot").wait_for()
    columns = page.locator(".trend-plot button")
    assert columns.count() >= 3
    assert page.locator(".trend-plot [aria-pressed=true] .sr-only").inner_text() == \
        "November 2026: 40% of 5 inspections"
    columns.nth(columns.count() - 2).click()
    page.wait_for_function("document.querySelector('.glance h2').innerText === 'Marathon County, October 2026'")


def test_a_record_that_fails_to_load_can_be_retried(page):
    blocked = {"on": True}

    def handle(route):
        route.abort() if blocked["on"] else route.continue_()

    page.route("**/data/facility/DEMO-MAPLE4.json", handle)
    page.get_by_role("button", name="Maple Fork Diner").click()
    alert = page.get_by_role("alert")
    alert.wait_for()
    assert "could not be loaded" in alert.inner_text()
    assert page.locator(".result").count() == 8            # the list still works

    blocked["on"] = False
    alert.get_by_role("button", name="Try again").click()
    page.wait_for_selector(".head h2")
    assert page.locator(".status-sentence").inner_text().startswith("One priority violation")


def test_reader_guide_explains_visits_and_complexity(page):
    guide = page.locator(".categories").inner_text()
    assert "Pre-inspection. An inspection before a license is issued" in guide
    assert "not a judgment of how the restaurant did" in guide


def test_a_search_lives_in_the_address_and_can_be_shared(page, site):
    page.goto(site + "?q=noodle")
    page.wait_for_selector(".result")
    assert page.input_value("#q") == "noodle"
    assert names(page) == ["Riverbend Noodle House"]

    page.fill("#q", "larkspur cafe")
    page.wait_for_function("location.search === '?q=larkspur+cafe'")
    page.get_by_role("button", name="Larkspur Cafe").click()
    page.wait_for_selector(".head h2")
    assert page.url.endswith("?q=larkspur+cafe#DEMO-LARKS3")   # search and record together
    page.fill("#q", "")
    page.wait_for_function("location.search === ''")


def test_search_box_unit_opens_the_lookup_with_the_search(browser, site):
    context = browser.new_context(viewport={"width": 420, "height": 300})
    page = context.new_page()
    page.goto(site + "?mode=search")
    form = page.get_by_role("search")
    form.wait_for()
    assert page.locator(".result").count() == 0          # it carries no data
    # Restaurant names are not dictionary words: no red underlines, no autofill.
    box = form.get_by_role("searchbox")
    assert box.get_attribute("spellcheck") == "false"
    assert box.get_attribute("autocomplete") == "off"
    assert "No scores, no rankings" in form.inner_text()
    form.get_by_role("searchbox").fill("halvorsen")
    form.get_by_role("button", name="Look up").click()
    page.wait_for_selector(".result")
    assert "q=halvorsen" in page.url and "mode=search" not in page.url
    assert names(page) == ["Halvorsen's Supper Club"]
    context.close()


def test_host_page_search_is_passed_into_the_embedded_lookup(browser, site):
    context = browser.new_context(viewport={"width": 900, "height": 800})
    page = context.new_page()
    page.goto(site + "embed-test.html?wpr_q=three+pines")
    frame = page.frame_locator("iframe").first
    frame.locator(".result").first.wait_for()
    assert frame.locator(".result-name").all_inner_texts() == ["Three Pines Tavern"]
    assert page.frame_locator("iframe").nth(2).get_by_role("search").count() == 1
    context.close()


def test_one_line_embed_fits_its_content_both_ways(browser, site):
    context = browser.new_context(viewport={"width": 900, "height": 800})
    page = context.new_page()
    page.goto(site + "embed-test.html")
    frame = page.frame_locator("iframe").first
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
    frame.get_by_role("button", name="Back to search").first.click()
    page.wait_for_function(f"({fits})() > {record} + 200")
    context.close()


def test_page_offers_no_sort_and_no_scoring_words(page):
    assert page.locator("select, [role=combobox], th[aria-sort]").count() == 0
    body = page.locator(".columns").inner_text().lower()
    for word in ("score", "grade", "rank", "worst", "rating:"):
        assert word not in body


def test_town_menu_narrows_the_list_and_stays_a_to_z(page):
    page.get_by_role("button", name="Wausau", exact=True).click()
    shown = names(page)
    assert len(shown) == 3 and shown == sorted(shown, key=str.casefold)
    page.wait_for_function("location.search === '?place=Wausau'")   # the address follows a frame later
    assert page.locator(".count").inner_text().startswith("3 of 8")
    page.fill("#q", "zzz")
    page.get_by_role("button", name="Clear the search").click()
    page.wait_for_function("location.search === ''")
    assert len(names(page)) == 8


def test_editors_note_is_labelled_dated_and_only_on_its_record(page, site):
    page.goto(site + "#DEMO-CEDAR7")
    page.reload()
    note = page.locator(".ed-note")
    note.wait_for()
    assert "note from wausau pilot & review" in note.inner_text().lower()
    assert "nov. 20, 2026" in note.inner_text().lower()
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".head h2")
    assert page.locator(".ed-note").count() == 0


# --- Illustration, icons, theme, loading and story graphics ---

def test_kitchen_drawing_lights_one_category_at_a_time(page):
    kitchen = page.locator(".kitchen")
    assert kitchen.get_attribute("data-show") == "priority"
    assert kitchen.locator("svg").get_attribute("aria-label").startswith("Drawing of a restaurant kitchen")
    keys = kitchen.locator(".kitchen-keys button")
    assert keys.count() == 3                                   # the county's three, no more
    core = page.get_by_role("button", name="Core. General sanitation")
    core.click()
    assert kitchen.get_attribute("data-show") == "core"
    assert core.get_attribute("aria-pressed") == "true"
    assert kitchen.locator(".kitchen-keys button[aria-pressed='true']").count() == 1
    assert "cracked tile" in core.inner_text()
    assert "not a picture of any restaurant" in kitchen.inner_text()


def test_rule_icons_are_decoration_and_share_one_colour(page, site):
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".items .item")
    page.get_by_role("button", name="Show details for Oct. 6, 2026").click()
    icons = page.locator(".item .rule-icon")
    assert icons.count() >= 2
    assert set(icons.evaluate_all("els => els.map(e => e.getAttribute('aria-hidden'))")) == {"true"}
    # Priority, priority foundation and core items are drawn in the same colour.
    assert len(set(icons.evaluate_all("els => els.map(e => getComputedStyle(e).color)"))) == 1


def test_theme_is_light_unless_asked_or_standing_alone_on_a_dark_device(browser, site):
    def theme(url, scheme):
        context = browser.new_context(color_scheme=scheme)
        pg = context.new_page()
        pg.goto(url)
        pg.wait_for_selector(".result")
        found = pg.evaluate("[document.documentElement.dataset.theme, getComputedStyle(document.body).backgroundColor]")
        context.close()
        return found

    assert theme(site, "light") == ["light", "rgb(246, 242, 233)"]
    assert theme(site, "dark")[0] == "dark"                    # standing alone: follows the device
    assert theme(site + "?theme=light", "dark")[0] == "light"
    assert theme(site + "?theme=dark", "light") == ["dark", "rgb(19, 25, 24)"]

    # Inside an embed the page around it is light, so the lookup stays light.
    context = browser.new_context(color_scheme="dark")
    pg = context.new_page()
    pg.set_content(f'<iframe src="{site}" style="width:900px;height:900px"></iframe>')
    frame = pg.frame_locator("iframe")
    frame.locator(".result").first.wait_for()
    assert frame.locator("html").get_attribute("data-theme") == "light"
    context.close()


def test_a_loading_record_shows_placeholders_and_says_so(page, site):
    held = []
    page.route("**/data/facility/DEMO-MAPLE4.json", lambda route: held.append(route))
    page.get_by_role("button", name="Maple Fork Diner").click()
    waiting = page.locator(".record-skeleton")
    waiting.wait_for()
    assert waiting.get_attribute("role") == "status"
    assert "Loading the record for Maple Fork Diner" in waiting.text_content()
    while not held:                      # the route handler runs on the next turn of the loop
        page.wait_for_timeout(50)
    held[0].continue_()
    page.wait_for_selector(".head h2")
    assert page.locator(".record-skeleton").count() == 0


@pytest.mark.parametrize("kind,height", [("social", 630), ("chart", 675)])
def test_story_graphics_are_fixed_size_countywide_and_stamped_as_demo(page, site, kind, height):
    names_in_data = names(page)
    page.goto(f"{site}?graphic={kind}&month=2026-11")
    graphic = page.locator(".graphic[data-ready]")
    graphic.wait_for()
    box = graphic.bounding_box()
    assert (round(box["width"]), round(box["height"])) == (1200, height)
    text = graphic.inner_text()
    assert "NOVEMBER 2026" in text.upper() and "40%" in text
    assert "Every figure here is invented" in text             # demo data never passes as real
    assert not [n for n in names_in_data if n in text]         # no restaurant is named
    assert page.locator(".result").count() == 0


# --- Refinements after the design review ---

def test_a_town_filter_that_hides_a_match_says_so_and_offers_the_county(page, site):
    page.goto(site + "?place=Athens")
    page.wait_for_selector(".result")
    page.get_by_label("Search by restaurant name").fill("larkspur")
    notice = page.locator(".results .notice").first
    assert "No restaurant matches that search in Athens." in notice.inner_text()
    assert "One restaurant matches when all of Marathon County is searched." in notice.inner_text()
    assert "Check the spelling" not in page.locator(".results").inner_text()
    page.get_by_role("button", name="Search all of Marathon County").click()
    assert names(page) == ["Larkspur Cafe"]


def test_record_says_how_long_ago_it_was_inspected_and_leads_items_with_the_category(page, site):
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".items .item")
    age = page.locator(".status-age").inner_text()
    assert age.startswith("Inspected ") and age.endswith(" ago")
    first = page.locator(".items .item").first
    assert first.locator(".item-cat").inner_text() == "Priority"          # the county's label, verbatim
    assert first.locator(".item-meta").inner_text().startswith("Food code ")
    # The category is said in words and weight, never in a colour of its own.
    cats = page.locator(".item-cat")
    page.get_by_role("button", name="Show details for Oct. 6, 2026").click()
    assert len(set(cats.evaluate_all("els => els.map(e => getComputedStyle(e).color)"))) == 1


def test_phone_record_has_back_at_top_and_bottom_and_neither_floats(page, site):
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".items .item")
    backs = page.get_by_role("button", name="Back to search")
    assert backs.count() == 2
    assert set(backs.evaluate_all("els => els.map(e => getComputedStyle(e).position)")) == {"static"}
    backs.last.click()
    page.wait_for_selector(".result")


# --- Lighter landing page ---

def test_phone_folds_town_and_letter_buttons_behind_one_toggle(page, site):
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(site)
    page.wait_for_selector(".result")
    toggle = page.get_by_role("button", name="Browse by town or first letter")
    assert toggle.get_attribute("aria-expanded") == "false"
    assert not page.get_by_role("group", name="Town or city").is_visible()
    assert not page.get_by_role("group", name="Jump to names starting with").is_visible()
    # The search box and the first result are what a phone reader meets.
    assert page.locator(".result").first.bounding_box()["y"] < 812
    toggle.click()
    page.get_by_role("button", name="Athens", exact=True).click()
    assert len(names(page)) >= 1
    toggle.click()                                             # folded again, the choice stays in view
    assert "Athens" in toggle.inner_text()

    # A shared link with a town chosen arrives with the buttons open.
    page.goto(site + "?place=Wausau")
    page.wait_for_selector(".result")
    assert page.get_by_role("group", name="Town or city").is_visible()


def test_wide_screen_keeps_the_town_and_letter_buttons_open_with_no_toggle(page):
    assert page.get_by_role("group", name="Town or city").is_visible()
    assert not page.get_by_role("button", name="Browse by town or first letter").is_visible()


def test_month_chart_is_one_tab_stop_and_arrow_keys_move_between_months(page):
    plot = page.locator(".trend-plot")
    plot.wait_for()
    assert plot.locator("button[tabindex='0']").count() == 1
    assert plot.locator("button[tabindex='-1']").count() == plot.locator("button").count() - 1
    plot.locator("button[aria-pressed='true']").focus()
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("document.querySelector('.glance h2').innerText === 'Marathon County, October 2026'")
    # Focus follows to the newly chosen column, so the keys keep working.
    page.wait_for_function("document.activeElement.matches('.trend-plot button[aria-pressed=\"true\"]')")
    # The chart runs up to the month shown, so the keys walk further back from here.
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("document.querySelector('.glance h2').innerText === 'Marathon County, September 2026'")


# --- Replies from restaurants ---

def test_a_reply_is_shown_as_the_restaurants_words_beside_its_record(page, site):
    page.goto(site + "#DEMO-HALVO2")
    page.reload()
    page.wait_for_selector(".head h2")
    reply = page.get_by_role("complementary", name="Reply from the restaurant")
    text = reply.inner_text()
    assert "RECEIVED NOV. 19, 2026" in text.upper()
    assert "Sam Halvorsen, owner, about the Nov. 12, 2026 inspection" in text
    assert "compressor was replaced" in text
    assert "has not checked what it says" in text and "does not change the county's record" in text
    assert "Demo data. A real entry" not in page.content()      # how it was confirmed stays in the newsroom
    # The county's finding is unchanged and still comes first.
    sentence = page.locator(".status-sentence")
    assert "priority violation" in sentence.inner_text()
    assert sentence.bounding_box()["y"] < reply.bounding_box()["y"]
    assert "reply of up to 200 words" in page.locator(".owner").inner_text()
    page.emulate_media(media="print")
    assert reply.is_visible()

    page.emulate_media(media="screen")
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".head h2")
    assert page.locator(".reply").count() == 0


def test_a_story_card_says_when_the_restaurant_has_replied(page, site):
    page.goto(site + "?card=DEMO-HALVO2")
    page.wait_for_selector(".card .status-sentence")
    assert "The restaurant has sent a reply." in page.locator(".card").inner_text()
    page.goto(site + "?card=DEMO-RIVER5")
    page.wait_for_selector(".card .status-sentence")
    assert "sent a reply" not in page.locator(".card").inner_text()


def test_a_result_row_shows_it_opens_a_record_and_the_record_is_named(page, site):
    page.goto(site)
    row = page.locator(".result").first
    row.wait_for()
    edge = row.evaluate("el => { const s = getComputedStyle(el, '::after');"
                        " return [s.content, s.borderTopWidth, s.position] }")
    assert edge == ['""', "2px", "absolute"]
    assert page.locator("article.detail").get_attribute("aria-label") == "Inspection record"
    page.goto(site + "#DEMO-HALVO2")
    page.reload()
    page.wait_for_selector(".head h2")
    assert (page.locator("article.detail").get_attribute("aria-label")
            == "Inspection record for Halvorsen's Supper Club")


def test_a_page_loaded_off_screen_shows_its_record_without_animating(browser, site):
    """A hidden page never advances an entrance animation: it must not start one."""
    names = "() => [...document.querySelectorAll('.record > *')].map(e => getComputedStyle(e).animationName)"
    shown = browser.new_context().new_page()
    shown.goto(site + "#DEMO-HALVO2")
    shown.wait_for_selector(".head h2")
    assert "motion" in shown.evaluate("document.documentElement.className")
    assert set(shown.evaluate(names)) == {"settle"}
    shown.context.close()

    context = browser.new_context()
    context.add_init_script("Object.defineProperty(Document.prototype, 'hidden', { get: () => true })")
    hidden = context.new_page()
    hidden.goto(site + "#DEMO-HALVO2")
    hidden.wait_for_selector(".head h2")
    assert "motion" not in hidden.evaluate("document.documentElement.className")
    assert set(hidden.evaluate(names)) == {"none"}
    assert hidden.locator(".status-sentence").first.evaluate("el => getComputedStyle(el).opacity") == "1"
    context.close()


# ------------------------------------------------------- a lookup still filling in

def _with_meta(page, **changes):
    """Serve meta.json with some values changed, as a real build would write them."""
    def handle(route):
        body = json.loads((DIST / "data" / "meta.json").read_text("utf-8"))
        body.update(changes)
        route.fulfill(json=body)
    page.route("**/data/meta.json", handle)


def test_a_partial_lookup_says_what_it_holds_and_that_missing_is_not_a_finding(page, site):
    page.goto(site)
    page.locator(".result").first.wait_for()
    line = page.locator(".coverage")
    assert line.inner_text() == ("This lookup holds eight restaurants so far, with inspections back to August 2024. "
                                 "It does not yet list every restaurant in Marathon County, and more are added each month.")
    last = page.locator(".result").last
    assert line.bounding_box()["y"] > last.bounding_box()["y"]

    page.fill("#q", "zzzz not here")
    miss = page.locator(".coverage-miss")
    miss.wait_for()
    text = miss.inner_text()
    assert "holds eight restaurants so far" in text
    assert "has not been added yet. That says nothing about its inspections." in text
    assert "healthspace.com" in miss.locator("a").get_attribute("href")
    assert page.locator(".coverage").count() == 0          # said once, not twice
    assert page.locator(".results .notice").count() == 1   # one box, not two
    assert miss.evaluate("el => el.parentElement.className") == "notice"

    page.fill("#q", "")
    page.locator("details.how summary").click()
    how = page.locator("details.how").inner_text()
    assert "What is here so far. The lookup holds eight restaurants, with inspections back to August 2024." in how
    assert how.index("What is included.") < how.index("What is here so far.") < how.index("Whose words these are.")


def test_a_complete_lookup_says_none_of_it(page, site):
    _with_meta(page, complete=True)
    page.goto(site)
    page.locator(".result").first.wait_for()
    assert page.locator(".coverage").count() == 0
    page.fill("#q", "zzzz not here")
    page.locator(".notice").first.wait_for()
    assert page.locator(".coverage-miss").count() == 0
    page.fill("#q", "")
    page.locator("details.how summary").click()
    assert "What is here so far" not in page.locator("details.how").text_content()


def test_a_small_month_is_shown_as_a_count_not_a_percentage(page, site):
    _with_meta(page, small_month=10)
    page.goto(site)
    figure = page.locator(".glance-number")
    figure.wait_for()
    assert figure.inner_text() == "2 of 5"
    body = page.locator(".glance-body").inner_text()
    assert "inspections recorded no priority violation" in body
    assert "Too few inspections are on record for this month for a percentage to be fair" in body
    assert "%" not in page.locator(".glance-figure").inner_text()
    assert page.locator(".glance .meter").count() == 0
    assert page.locator(".trend-now").inner_text() == "November 2026: 2 of 5 inspections"
    columns = page.locator(".trend-plot button")
    assert columns.count() == page.locator(".trend-plot button.is-small").count() > 0
    assert "%" not in " ".join(columns.all_inner_texts())
    assert "An outlined column is a month with too few inspections" in page.locator(".trend").inner_text()

    page.goto(site + "?graphic=social&month=2026-11")
    page.wait_for_selector(".graphic[data-ready]")
    assert page.locator(".graphic-number").inner_text() == "2 of 5"
    assert "%" not in page.locator(".graphic-figure").inner_text()
    page.goto(site + "?graphic=chart&month=2026-11")
    page.wait_for_selector(".graphic[data-ready]")
    assert "%" not in " ".join(page.locator(".graphic-col-value").all_inner_texts())


def test_the_demo_keeps_the_ordinary_percentage(page, site):
    page.goto(site)
    figure = page.locator(".glance-number")
    figure.wait_for()
    assert figure.inner_text() == "40%"
    assert page.locator(".trend-plot button.is-small").count() == 0


# ------------------------------------------------ records on the page that embeds

def test_an_embedded_record_has_its_own_address_on_the_host_page(browser, site):
    context = browser.new_context(viewport={"width": 900, "height": 800})
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    page = context.new_page()
    host = site + "embed-test.html"

    # Arriving with the address opens the record.
    page.goto(host + "#record=DEMO-HALVO2")
    frame = page.frame_locator("iframe").first
    frame.locator(".head h2").wait_for()
    assert frame.locator(".head h2").inner_text() == "Halvorsen's Supper Club"

    # "Copy link" gives the host page, not the address inside the frame.
    frame.locator("button", has_text="Copy link to this record").click()
    frame.get_by_text("Link copied").wait_for()
    assert page.evaluate("navigator.clipboard.readText()") == host + "#record=DEMO-HALVO2"

    # Closing the record clears the address; opening another sets it.
    frame.get_by_role("button", name="Back to search").first.click()
    page.wait_for_function("location.hash === ''")
    frame.get_by_role("button", name="Larkspur Cafe").click()
    page.wait_for_function("location.hash === '#record=DEMO-LARKS3'")

    # A hand-edited address on the host page moves the lookup.
    page.evaluate("location.hash = '#record=DEMO-RIVER5'")
    page.wait_for_function(
        "document.querySelector('iframe').contentDocument.querySelector('.head h2')?.textContent === 'Riverbend Noodle House'")
    context.close()


def test_the_host_page_keeps_an_anchor_of_its_own_and_its_search(browser, site):
    context = browser.new_context(viewport={"width": 900, "height": 800})
    page = context.new_page()
    page.goto(site + "embed-test.html?wpr_q=larkspur#comments")
    frame = page.frame_locator("iframe").first
    frame.locator(".result").first.wait_for()
    assert "page=" in page.locator("iframe").first.get_attribute("src")
    assert "wpr_q" not in page.locator("iframe").first.get_attribute("src").split("page=")[1]
    frame.get_by_role("button", name="Larkspur Cafe").click()
    frame.locator(".head h2").wait_for()
    assert page.evaluate("location.hash") == "#comments"       # not ours to replace
    context.close()


def test_a_fixed_header_height_keeps_the_lookup_clear_of_it(browser, site):
    context = browser.new_context(viewport={"width": 600, "height": 700})
    page = context.new_page()
    page.goto(site + "embed-test.html")
    page.evaluate("document.querySelector('iframe').style.scrollMarginTop = '90px'")   # as data-offset=\"90\" sets
    assert page.evaluate("getComputedStyle(document.querySelector('iframe')).scrollMarginTop") == "90px"
    context.close()


def test_a_lookup_nobody_has_added_to_lately_says_so_near_the_top(page, site):
    _with_meta(page, last_added="2026-01-05", stale_after_days=45)
    page.goto(site)
    note = page.locator(".stale")
    note.wait_for()
    assert note.inner_text() == ("The newest record in this lookup was added Jan. 5, 2026. Inspections since "
                                 "then are not here yet. The county's site has the latest reports.")
    assert "healthspace.com" in note.locator("a").get_attribute("href")
    assert note.bounding_box()["y"] < page.locator("#q").bounding_box()["y"]
    page.emulate_media(media="print")
    assert note.is_visible()


def test_no_out_of_date_line_on_fresh_or_invented_data(page, site):
    page.goto(site)                                         # the demo: never
    page.locator(".result").first.wait_for()
    assert page.locator(".stale").count() == 0
    _with_meta(page, last_added="2999-01-01", stale_after_days=45)
    page.reload()
    page.locator(".result").first.wait_for()
    assert page.locator(".stale").count() == 0


def test_a_reply_keeps_its_paragraphs(page, site):
    def handle(route):
        body = json.loads((DIST / "data" / "facility" / "DEMO-HALVO2.json").read_text("utf-8"))
        body["replies"][0]["text"] = "First paragraph.\n\nSecond paragraph."
        route.fulfill(json=body)
    page.route("**/data/facility/DEMO-HALVO2.json", handle)
    page.goto(site + "#DEMO-HALVO2")
    page.wait_for_selector(".reply blockquote p")
    assert page.locator(".reply blockquote p").all_inner_texts() == ["First paragraph.", "Second paragraph."]


def test_the_footer_sends_a_concern_to_the_county_and_the_method_says_why_no_score(page, site):
    page.goto(site)
    concern = page.locator("footer .concern")
    assert concern.inner_text().startswith("To report a concern about a restaurant, or an illness after eating at one, "
                                           "contact the Marathon County Health Department at 715-261-1900")
    assert concern.locator("a").get_attribute("href") == \
        "https://www.marathoncounty.gov/services/licenses-permits/food-restaurants"
    assert "did not meaningfully predict cleanliness later" in page.locator("details.how").text_content()


def test_a_small_month_does_not_list_the_rules_cited_most_often(page, site):
    _with_meta(page, small_month=10)
    page.goto(site)
    page.locator(".glance-small").wait_for()
    assert page.locator(".cited-small").inner_text() == (
        "Too few inspections are on record for this month to say which rules were cited most often.")
    assert page.locator("ol.cited").count() == 0


def test_a_record_with_no_routine_inspection_is_not_labelled_most_recent(page, site):
    page.goto(site + "#DEMO-JUNIP8")
    page.wait_for_selector(".head h2")
    assert page.locator(".detail .status-label").first.inner_text().upper() == "ROUTINE INSPECTION"
