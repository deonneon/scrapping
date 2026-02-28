"""
Smoke test: Plain Playwright Chromium HEADLESS - DuckDuckGo search
Baseline comparison - no anti-detection. Tests if vanilla Playwright gets blocked.
"""

import sys
import time
from playwright.sync_api import sync_playwright


SEARCH_TERM = "python programming"
TIMEOUT = 15000  # ms


def main():
    print("=" * 60)
    print("PLAYWRIGHT CHROMIUM HEADLESS - DuckDuckGo Smoke Test")
    print("=" * 60)

    print(f"\n[*] Search term: '{SEARCH_TERM}'")
    print("[*] Starting Playwright Chromium in HEADLESS mode...")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 720},
            )
            page = context.new_page()
            print("[+] Browser launched successfully")

            # 1. Navigate to DuckDuckGo
            print("[*] Navigating to DuckDuckGo...")
            page.goto("https://duckduckgo.com", timeout=TIMEOUT)
            print(f"[+] Page loaded: {page.title()}")

            # 2. Check for block
            if _check_blocked(page):
                browser.close()
                return 1

            # 3. Perform search
            print(f"[*] Searching for '{SEARCH_TERM}'...")
            search_input = page.wait_for_selector('input[name="q"]', timeout=TIMEOUT)
            search_input.fill(SEARCH_TERM)
            search_input.press("Enter")

            # 4. Wait for results
            print("[*] Waiting for search results...")
            page.wait_for_load_state("domcontentloaded", timeout=TIMEOUT)
            time.sleep(2)

            # 5. Check for block
            if _check_blocked(page):
                browser.close()
                return 1

            # 6. Verify results
            results = page.query_selector_all('article, [data-result], .result, li[data-layout="organic"]')
            title = page.title()

            print(f"[+] Page title: {title}")
            print(f"[+] Result elements found: {len(results)}")

            if len(results) > 0:
                print("\n[PASS] Search completed successfully - NOT BLOCKED")
                for i, r in enumerate(results[:3]):
                    text = r.inner_text()[:100].replace("\n", " ")
                    print(f"    Result {i+1}: {text}...")
                browser.close()
                return 0
            else:
                alt = page.query_selector_all("a[href]")
                relevant = [a for a in alt if SEARCH_TERM.split()[0].lower() in (a.inner_text() or "").lower()]
                if relevant:
                    print(f"[+] Found {len(relevant)} relevant links")
                    print("\n[PASS] Search completed - NOT BLOCKED")
                    browser.close()
                    return 0
                print("\n[WARN] No result elements found")
                print(f"[DEBUG] Page URL: {page.url}")
                browser.close()
                return 1

    except Exception as e:
        print(f"\n[FAIL] Error: {e}")
        return 1


def _check_blocked(page):
    """Check for actual bot-detection blocks, ignoring false positives from CSS/SVG/font names."""
    captcha = page.query_selector('[class*="captcha" i], [id*="captcha" i], .g-recaptcha, iframe[src*="captcha"]')
    if captcha and captcha.is_visible():
        print(f"\n[FAIL] BLOCKED - CAPTCHA element detected")
        print(f"[DEBUG] Page URL: {page.url}")
        return True

    body = page.query_selector("body")
    if body:
        visible_text = body.inner_text().lower()
        block_phrases = [
            "unusual traffic",
            "verify you are human",
            "access denied",
            "please complete the security check",
            "your request has been blocked",
            "are you a robot",
        ]
        for phrase in block_phrases:
            if phrase in visible_text:
                print(f"\n[FAIL] BLOCKED - Detected: '{phrase}'")
                print(f"[DEBUG] Page URL: {page.url}")
                print(f"[DEBUG] Page title: {page.title()}")
                return True
    return False


if __name__ == "__main__":
    sys.exit(main())
