"""Run the axe-core accessibility engine against every state of the embed.

Uses the demo build (see test_embed_browser.py) and axe-core from
web/node_modules. Any WCAG 2.1 A or AA violation fails the test and prints
the rule, the element and the fix axe suggests.
"""

import pytest

from tests.conftest import ROOT
from tests.test_embed_browser import _demo_build_present, browser, site  # noqa: F401 (fixtures)

AXE = ROOT / "web" / "node_modules" / "axe-core" / "axe.min.js"

pytestmark = pytest.mark.skipif(
    not (_demo_build_present() and AXE.exists()),
    reason="needs the demo build and web/node_modules/axe-core")

RUN = """async () => {
  const result = await axe.run(document, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
  });
  return result.violations.map((v) => ({
    rule: v.id, impact: v.impact, help: v.help,
    nodes: v.nodes.slice(0, 4).map((n) => n.target.join(' ') + ' :: ' + (n.failureSummary || '').replace(/\\s+/g, ' ')),
  }));
}"""


def audit(page):
    # Let entrance animations finish: axe reads colors mid-fade otherwise.
    page.wait_for_timeout(900)
    page.add_script_tag(path=str(AXE))
    violations = page.evaluate(RUN)
    report = "\n".join(f"{v['rule']} ({v['impact']}): {v['help']}\n    " + "\n    ".join(v["nodes"])
                       for v in violations)
    assert not violations, "\n" + report


@pytest.fixture(params=[(1280, 900), (375, 812)], ids=["desktop", "phone"])
def page(request, browser, site):  # noqa: F811
    width, height = request.param
    context = browser.new_context(viewport={"width": width, "height": height})
    pg = context.new_page()
    pg.goto(site)
    pg.wait_for_selector(".result")
    yield pg
    context.close()


def test_list_with_glance_panel(page):
    page.locator(".glance-number").wait_for()
    audit(page)


def test_search_with_marks_and_no_results(page):
    page.fill("#q", "noodle wausau")
    audit(page)
    page.fill("#q", "halverson")
    page.locator(".suggest").wait_for()
    audit(page)


def test_open_record_with_everything_expanded(page, site):  # noqa: F811
    page.goto(site + "#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".head h2")
    page.get_by_role("button", name="Show facilities and maintenance (1 item)").click()
    for name in ("Show details for Oct. 27, 2026 · Follow-up", "Show details for Oct. 6, 2026 · Routine"):
        page.get_by_role("button", name=name).click()
    page.locator("details.how summary").click()
    audit(page)


def test_record_with_streak_and_record_with_no_routine(page, site):  # noqa: F811
    for record in ("DEMO-LARKS3", "DEMO-JUNIP8"):
        page.goto(site + "#" + record)
        page.reload()
        page.wait_for_selector(".head h2")
        audit(page)


def test_search_box_unit(page, site):  # noqa: F811
    page.goto(site + "?mode=search")
    page.get_by_role("search").wait_for()
    audit(page)


def test_story_card(page, site):  # noqa: F811
    page.goto(site + "?card=DEMO-HALVO2")
    page.wait_for_selector(".card .status-sentence")
    audit(page)


def test_dark_theme_record_and_list(page, site):  # noqa: F811
    page.goto(site + "?theme=dark")
    page.locator(".glance-number").wait_for()
    page.get_by_role("button", name="Priority foundation.").click()
    audit(page)
    page.goto(site + "?theme=dark#DEMO-RIVER5")
    page.reload()
    page.wait_for_selector(".head h2")
    page.get_by_role("button", name="Show details for Oct. 6, 2026 · Routine").click()
    audit(page)


def test_story_graphics(page, site):  # noqa: F811
    for kind in ("social", "chart"):
        page.set_viewport_size({"width": 1200, "height": 700})
        page.goto(f"{site}?graphic={kind}")
        page.locator(".graphic[data-ready]").wait_for()
        audit(page)
