"""Pictures and a newsletter block for the monthly story.

    python -m build.story_graphics                    latest month
    python -m build.story_graphics --month 2026-11
    python -m build.story_graphics --link https://wausaupilotandreview.com/...

Reads the built embed in web/dist (run `npm --prefix web run build` first) and
writes to out/graphics/<YYYY-MM>/:

    social.png        1200 x 630   social posts and link previews
    chart.png         1200 x 675   the body of the story
    newsletter.html   a block to paste into the newsletter

Everything here is countywide. No restaurant is named or counted. If the
build holds demo data, every picture says so.
"""

import argparse
import functools
import html
import json
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
OUT = ROOT / "out" / "graphics"
PICTURES = {"social": (1200, 630), "chart": (1200, 675)}
MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")


class GraphicsProblem(Exception):
    """The graphics cannot be made as things stand. The message says why."""


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def month_name(month):
    year, number = month.split("-")
    return f"{MONTHS[int(number) - 1]} {year}"


def load_summary(dist, month=None):
    """(month, summary, demo) from the built data. Raises when it is not there."""
    data = Path(dist) / "data"
    index = data / "month" / "index.json"
    if not index.exists():
        raise GraphicsProblem(f"no monthly summaries in {data}. Build the embed first.")
    months = json.loads(index.read_text("utf-8"))["months"]
    if not months:
        raise GraphicsProblem("the build holds no monthly summary yet.")
    month = month or months[-1]
    if month not in months:
        raise GraphicsProblem(f"no summary for {month}. Built months: {', '.join(months)}.")
    summary = json.loads((data / "month" / f"{month}.json").read_text("utf-8"))
    demo = json.loads((data / "meta.json").read_text("utf-8")).get("demo") is True
    return month, summary, demo


def newsletter_block(summary, demo, link=None):
    """An email-safe block: one table, inline styles, system fonts, no images."""
    total, clear = summary["inspections"], summary["no_priority_count"]
    percent = round(summary["no_priority_share"] * 100) if total else 0
    rows = "".join(
        f'<tr><td style="padding:6px 0;border-top:1px solid #D9D3C4;font:15px/1.4 Arial,sans-serif;color:#1F2A28;">'
        f'{html.escape(c["title"].title())} <span style="color:#55615E;">(food code {html.escape(c["code"])})</span></td>'
        f'<td align="right" style="padding:6px 0;border-top:1px solid #D9D3C4;font:14px/1.4 Courier,monospace;color:#55615E;white-space:nowrap;">'
        f'{c["count"]} {"time" if c["count"] == 1 else "times"}</td></tr>'
        for c in summary["priority_codes"][:3])
    cited = (
        '<tr><td colspan="2" style="padding:14px 0 6px;font:bold 13px/1.4 Arial,sans-serif;color:#55615E;'
        'text-transform:uppercase;letter-spacing:1px;">Rules inspectors cited most often</td></tr>' + rows
    ) if rows else ""
    button = (
        f'<tr><td colspan="2" style="padding:16px 0 0;"><a href="{html.escape(link, quote=True)}" '
        'style="display:inline-block;background:#2A6259;color:#FFFFFF;font:bold 15px/1 Arial,sans-serif;'
        'text-decoration:none;padding:12px 18px;border-radius:6px;">Look up a restaurant</a></td></tr>'
    ) if link else ""
    stamp = (
        '<tr><td colspan="2" style="padding:0 0 10px;font:13px/1.4 Courier,monospace;color:#1F2A28;">'
        'Demonstration data. Every figure here is invented.</td></tr>'
    ) if demo else ""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        'style="max-width:600px;background:#F6F2E9;border-top:4px solid #32373C;">'
        '<tr><td style="padding:18px 20px 20px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
        f'{stamp}'
        '<tr><td colspan="2" style="font:13px/1.4 Courier,monospace;color:#55615E;text-transform:uppercase;letter-spacing:1px;">'
        f'Marathon County restaurant inspections &middot; {month_name(summary["month"])}</td></tr>'
        f'<tr><td colspan="2" style="padding:8px 0 0;font:bold 56px/1 Georgia,serif;color:#2A6259;">{percent}%</td></tr>'
        '<tr><td colspan="2" style="padding:6px 0 0;font:20px/1.3 Georgia,serif;color:#1F2A28;">'
        'of inspections recorded no priority violation '
        f'<span style="font:14px/1.3 Courier,monospace;color:#55615E;">({clear} of {total})</span></td></tr>'
        f'{cited}{button}'
        '<tr><td colspan="2" style="padding:14px 0 0;font:12px/1.5 Arial,sans-serif;color:#55615E;">'
        'Source: Marathon County Health Department inspection reports. Counts are countywide.</td></tr>'
        '</table></td></tr></table>\n'
    )


def photograph(dist, month, out_dir):
    """Screenshot each picture from the built embed. Returns the files written."""
    from playwright.sync_api import sync_playwright

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(dist)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    written = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for kind, (width, height) in PICTURES.items():
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
                page.goto(f"{base}?graphic={kind}&month={month}")
                page.wait_for_selector(".graphic[data-ready]")
                page.evaluate("document.fonts.ready")
                path = out_dir / f"{kind}.png"
                page.locator(".graphic").screenshot(path=str(path))
                written.append(path)
                page.close()
            browser.close()
    finally:
        server.shutdown()
    return written


def build(dist=DIST, out=OUT, month=None, link=None, log=print):
    month, summary, demo = load_summary(dist, month)
    out_dir = Path(out) / month
    out_dir.mkdir(parents=True, exist_ok=True)
    written = photograph(dist, month, out_dir)
    block = out_dir / "newsletter.html"
    block.write_text(newsletter_block(summary, demo, link), "utf-8")
    for path in written + [block]:
        log(f"wrote {path}")
    if demo:
        log("These are demo figures. Each picture is stamped to say so.")
    return written + [block]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--month", help="YYYY-MM; the latest built month when left out")
    parser.add_argument("--link", help="address of the lookup page, for the newsletter button")
    parser.add_argument("--dist", type=Path, default=DIST)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        build(args.dist, args.out, args.month, args.link)
    except GraphicsProblem as problem:
        sys.exit(f"No graphics made: {problem}")


if __name__ == "__main__":
    main()
