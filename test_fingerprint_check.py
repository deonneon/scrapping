"""
Smoke test: Camoufox vs Playwright fingerprint leak detection.
Visits a bot detection page and compares what each browser exposes.
"""

import sys
import time
from camoufox.sync_api import Camoufox
from playwright.sync_api import sync_playwright


DETECTION_URL = "https://bot.sannysoft.com/"
TIMEOUT = 20000

# Camoufox's bundled Firefox can't decompress brotli/zstd
CAMOUFOX_CONFIG = {"headers.Accept-Encoding": "gzip, deflate"}


def run_camoufox():
    print("\n--- CAMOUFOX (headless) ---")
    try:
        with Camoufox(headless=True, config=CAMOUFOX_CONFIG) as browser:
            page = browser.new_page()
            page.goto(DETECTION_URL, timeout=TIMEOUT, wait_until="networkidle")
            time.sleep(3)

            results = page.evaluate("""() => {
                const rows = document.querySelectorAll('table tr');
                const data = {};
                rows.forEach(row => {
                    const cells = row.querySelectorAll('td');
                    if (cells.length >= 2) {
                        const key = cells[0].innerText.trim();
                        const val = cells[1].innerText.trim();
                        const cls = cells[1].className || '';
                        data[key] = {value: val, status: cls};
                    }
                });
                return data;
            }""")

            return results
    except Exception as e:
        print(f"  [ERROR] {e}")
        return {}


def run_playwright():
    print("\n--- PLAYWRIGHT CHROMIUM (headless) ---")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(DETECTION_URL, timeout=TIMEOUT, wait_until="networkidle")
            time.sleep(3)

            results = page.evaluate("""() => {
                const rows = document.querySelectorAll('table tr');
                const data = {};
                rows.forEach(row => {
                    const cells = row.querySelectorAll('td');
                    if (cells.length >= 2) {
                        const key = cells[0].innerText.trim();
                        const val = cells[1].innerText.trim();
                        const cls = cells[1].className || '';
                        data[key] = {value: val, status: cls};
                    }
                });
                return data;
            }""")

            browser.close()
            return results
    except Exception as e:
        print(f"  [ERROR] {e}")
        return {}


def main():
    print("=" * 60)
    print("FINGERPRINT LEAK COMPARISON")
    print(f"Detection page: {DETECTION_URL}")
    print("=" * 60)

    camoufox_results = run_camoufox()
    playwright_results = run_playwright()

    print("\n" + "=" * 60)
    print("COMPARISON TABLE")
    print("=" * 60)
    print(f"{'Test':<30} {'Camoufox':<20} {'Playwright':<20}")
    print("-" * 70)

    all_keys = sorted(set(list(camoufox_results.keys()) + list(playwright_results.keys())))

    camoufox_pass = 0
    playwright_pass = 0

    for key in all_keys:
        c_val = camoufox_results.get(key, {}).get("value", "N/A")[:18]
        p_val = playwright_results.get(key, {}).get("value", "N/A")[:18]
        c_status = camoufox_results.get(key, {}).get("status", "")
        p_status = playwright_results.get(key, {}).get("status", "")

        c_icon = "PASS" if "passed" in c_status.lower() else "FAIL" if "failed" in c_status.lower() else "?"
        p_icon = "PASS" if "passed" in p_status.lower() else "FAIL" if "failed" in p_status.lower() else "?"

        if c_icon == "PASS":
            camoufox_pass += 1
        if p_icon == "PASS":
            playwright_pass += 1

        print(f"{key:<30} {c_icon + ': ' + c_val:<20} {p_icon + ': ' + p_val:<20}")

    total = len(all_keys) if all_keys else 1
    print("-" * 70)
    print(f"{'TOTAL PASSED':<30} {camoufox_pass}/{total:<19} {playwright_pass}/{total}")

    print("\n" + "=" * 60)
    print("VERDICT")
    print("=" * 60)
    if camoufox_pass > playwright_pass:
        print("[+] Camoufox has BETTER anti-detection than plain Playwright")
    elif camoufox_pass == playwright_pass:
        print("[=] Both performed similarly on detection tests")
    else:
        print("[-] Plain Playwright performed better (unexpected)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
