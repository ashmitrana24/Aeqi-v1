"""Playwright E2E Test Suite Runner & Repeatability Prover.

Runs the full 88-test Playwright suite with workers=1, writes a timestamped
JSON report to eval/results/playwright_<timestamp>.json, and prints exact
counts parsed directly from that JSON file.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend"
RESULTS_DIR = REPO_ROOT / "eval" / "results"


def count_results_from_json(json_path: Path) -> dict[str, int]:
    """Parse a Playwright JSON reporter output file and count test statuses."""
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    passed = 0
    failed = 0
    skipped = 0
    flaky = 0

    def process_suite(suite: dict) -> None:
        nonlocal passed, failed, skipped, flaky
        for spec in suite.get("specs", []):
            for test in spec.get("tests", []):
                status = test.get("status")
                # In playwright json, test.status can be "expected", "unexpected", "flaky", "skipped"
                # Check results
                results = test.get("results", [])
                if status == "expected":
                    passed += 1
                elif status == "unexpected":
                    failed += 1
                elif status == "flaky":
                    flaky += 1
                elif status == "skipped":
                    skipped += 1
                else:
                    # Fallback inspect results
                    if results and results[-1].get("status") == "passed":
                        passed += 1
                    else:
                        failed += 1

        for child in suite.get("suites", []):
            process_suite(child)

    for root_suite in data.get("suites", []):
        process_suite(root_suite)

    total = passed + failed + skipped + flaky
    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "flaky": flaky,
    }


def run_suite(delete_before: bool = False, output_file: Path | None = None) -> tuple[Path, dict[str, int]]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_file = output_file or (RESULTS_DIR / f"playwright_{ts}.json")

    if delete_before:
        setup_script = REPO_ROOT / "backend" / "scripts" / "setup_e2e_users.py"
        print(f"Deleting 3 test accounts before run using {setup_script.name}...")
        subprocess.run([sys.executable, str(setup_script), "--delete"], check=True)

    env = os.environ.copy()
    env["PLAYWRIGHT_JSON_OUTPUT_NAME"] = str(report_file.resolve())

    print(f"\n--- Running Playwright Full Suite -> {report_file.name} ---")
    cmd = "npx playwright test"
    # Using shell=True on Windows to execute npx via cmd/powershell
    res = subprocess.run(cmd, cwd=str(FRONTEND_DIR), env=env, shell=True)

    if not report_file.exists():
        raise FileNotFoundError(f"Expected JSON report not produced at: {report_file}")

    counts = count_results_from_json(report_file)
    print(f"\nReport written to: {report_file.resolve()}")
    print(f"Counts from file: Total={counts['total']}, Passed={counts['passed']}, Failed={counts['failed']}, Skipped={counts['skipped']}")

    return report_file, counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--delete-before", action="store_true", help="Delete 3 test accounts before running")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path")
    args = parser.parse_args()

    report_path, counts = run_suite(delete_before=args.delete_before, output_file=args.out)
    if counts["failed"] > 0:
        sys.exit(1)

