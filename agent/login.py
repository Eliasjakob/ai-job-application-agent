"""One-time manual LinkedIn login. Saves the session to storageState.json.

The script auto-detects when you are logged in by polling page.url for one of
the typical post-login paths (/feed, /in/, /jobs, /messaging, …). No need to
press Enter — the storage state is saved as soon as a logged-in URL appears.
"""

import re
from pathlib import Path

from config import LOCALE, STORAGE_STATE
from playwright.sync_api import sync_playwright

LOGGED_IN_URL = re.compile(r"linkedin\.com/(feed|in/|jobs|mynetwork|messaging|notifications)")


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(locale=LOCALE)
        page = ctx.new_page()
        page.goto("https://www.linkedin.com/login")
        print(
            "\n→ A browser window is open. Please log in manually (including 2FA).\n"
            "  As soon as you reach your LinkedIn home/feed page, this script\n"
            "  saves your session automatically.\n"
            "  (Timeout: 10 minutes)\n"
        )
        try:
            page.wait_for_url(LOGGED_IN_URL, timeout=600_000)
        except Exception as e:
            print(f"❌ No login detected within 10 minutes: {e}")
            browser.close()
            return
        page.wait_for_timeout(2000)
        Path(STORAGE_STATE).parent.mkdir(parents=True, exist_ok=True)
        ctx.storage_state(path=STORAGE_STATE)
        print(f"✓ Session saved: {STORAGE_STATE}")
        browser.close()


if __name__ == "__main__":
    main()
