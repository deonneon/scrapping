"""
Runner: Execute all smoke tests and produce a summary report.
"""

import subprocess
import sys
import time


TESTS = [
    ("Camoufox Headless", "test_camoufox_headless.py"),
    ("Camoufox Headed", "test_camoufox_headed.py"),
    ("Playwright Headless", "test_playwright_headless.py"),
    ("Playwright Headed", "test_playwright_headed.py"),
    ("Fingerprint Comparison", "test_fingerprint_check.py"),
]


def main():
    print("=" * 70)
    print("  SCRAPING SMOKE TEST SUITE")
    print("  Testing: Camoufox & Playwright vs DuckDuckGo")
    print("=" * 70)

    results = []

    for name, script in TESTS:
        print(f"\n{'#' * 70}")
        print(f"# Running: {name}")
        print(f"# Script:  {script}")
        print(f"{'#' * 70}\n")

        start = time.time()
        try:
            result = subprocess.run(
                [sys.executable, script],
                capture_output=False,
                timeout=120,
            )
            elapsed = time.time() - start
            status = "PASS" if result.returncode == 0 else "FAIL"
        except subprocess.TimeoutExpired:
            elapsed = 120
            status = "TIMEOUT"
        except Exception as e:
            elapsed = time.time() - start
            status = f"ERROR: {e}"

        results.append((name, status, elapsed))
        print(f"\n>>> {name}: {status} ({elapsed:.1f}s)")

    # Summary
    print("\n\n" + "=" * 70)
    print("  SUMMARY REPORT")
    print("=" * 70)
    print(f"\n{'Test':<30} {'Result':<12} {'Time':<10}")
    print("-" * 52)

    for name, status, elapsed in results:
        print(f"{name:<30} {status:<12} {elapsed:.1f}s")

    passed = sum(1 for _, s, _ in results if s == "PASS")
    total = len(results)
    print("-" * 52)
    print(f"{'Total':<30} {passed}/{total} passed")

    if passed == total:
        print("\nAll tests passed - no blocking detected!")
    else:
        failed = [name for name, s, _ in results if s != "PASS"]
        print(f"\nFailed tests: {', '.join(failed)}")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
