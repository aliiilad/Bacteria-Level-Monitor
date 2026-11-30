"""Open the live app in a real (headless) browser so Streamlit Community Cloud doesn't put it to
sleep, and wake it up if it already fell asleep.

A free Streamlit app sleeps after about 12 hours with no visitors; the next visitor then sees
"This app has gone to sleep" and has to click a button and wait. A plain HTTP request doesn't count
as a visit, so this uses a browser. Each visit also runs the app's own database keep-alive, which
stops the free Supabase project from pausing.

Run by .github/workflows/keep_awake.yml. Locally:
    pip install playwright && python -m playwright install chromium
    python scripts/keep_awake.py https://safebeachesoahu.streamlit.app
"""
import os
import sys

from playwright.sync_api import sync_playwright

DEFAULT_URL = "https://safebeachesoahu.streamlit.app"
WAKE_BUTTON = "button:has-text('get this app back up')"  # Streamlit's "Yes, get this app back up!"
APP_TEXT = "Is it safe to swim today?"  # the hero headline: seeing it means the app really loaded


def app_loaded(page):
    """True once the headline shows, either on the page or inside Streamlit Cloud's app frame."""
    return any(frame.get_by_text(APP_TEXT).count() for frame in page.frames)


def visit(url, wait_seconds=240):
    with sync_playwright() as p:
        # CHROMIUM_PATH: use an already-installed Chromium instead of Playwright's own (local testing)
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        woke = False
        for second in range(wait_seconds):
            if app_loaded(page):
                print(f"App is up ({'woken from sleep' if woke else 'was already awake'}) after {second} s: {url}")
                browser.close()
                return True
            wake = page.locator(WAKE_BUTTON)
            if not woke and wake.count():
                print("App was asleep. Clicking the wake-up button...")
                wake.first.click()
                woke = True
            page.wait_for_timeout(1000)
        page.screenshot(path="keep_awake_failure.png", full_page=True)
        browser.close()
        print(f"The app didn't load within {wait_seconds} s: {url} (screenshot: keep_awake_failure.png)")
        return False


if __name__ == "__main__":
    sys.exit(0 if visit(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL) else 1)
