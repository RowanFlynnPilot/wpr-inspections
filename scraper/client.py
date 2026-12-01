"""One polite browser session for the county portal.

One browser context, sequential requests, a pause before every page load and
a User-Agent that names Wausau Pilot & Review. If the portal refuses the
request or shows a bot check, this raises PortalBlocked. It never tries to
get past either one.
"""

import time

from playwright.sync_api import sync_playwright

from scraper.config import PAUSE_SECONDS, USER_AGENT


class PortalBlocked(Exception):
    """The portal refused the request or asked for a human check."""


BOT_CHECK_MARKERS = ("confirm you are human", "security check")


def raise_if_blocked(status, title, url):
    """Pure check, split out so it can be tested without a browser."""
    if status != 200:
        raise PortalBlocked(f"HTTP {status} for {url} (page title: {title!r})")
    lowered = title.lower()
    if any(marker in lowered for marker in BOT_CHECK_MARKERS):
        raise PortalBlocked(f"bot check shown for {url} (page title: {title!r})")


class Portal:
    """Context manager: `with Portal() as portal: html = portal.get(url)`."""

    def __enter__(self):
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch()
        self._context = self._browser.new_context(user_agent=USER_AGENT)
        self.page = self._context.new_page()
        return self

    def __exit__(self, *exc):
        self._browser.close()
        self._pw.stop()

    def pause(self):
        time.sleep(PAUSE_SECONDS)

    def get(self, url):
        """Load a URL and return its HTML once the page has settled."""
        self.pause()
        response = self.page.goto(url, wait_until="networkidle")
        raise_if_blocked(response.status, self.page.title(), url)
        return self.page.content()
