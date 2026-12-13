"""Keep full test diagnostics and reject findings outside explained categories."""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "after"


def run_tool(arguments: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        check=False,
    )


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    vulture = run_tool(["vulture", "tests"])
    (OUTPUT / "vulture-tests.txt").write_text(
        vulture.stdout + vulture.stderr, encoding="utf-8"
    )
    expected = re.compile(
        r"unused attribute '(return_value|side_effect|text)'|unused method 'server_for_tests'"
    )
    unexpected_vulture = [
        line for line in vulture.stdout.splitlines() if not expected.search(line)
    ]
    bandit = run_tool(["bandit", "-r", "tests", "-f", "json"])
    (OUTPUT / "bandit-tests.json").write_text(bandit.stdout, encoding="utf-8")
    (OUTPUT / "bandit-tests-stderr.txt").write_text(bandit.stderr, encoding="utf-8")
    data = json.loads(bandit.stdout)
    counts = Counter(item["test_id"] for item in data["results"])
    allowed = {
        "B101": "pytest assertions are the test oracle; pytest rewrites assertions.",
        "B105": "Dummy credentials in isolated mocks or the local teaching server.",
        "B106": "Dummy credentials passed to test-only API calls.",
        "B404": "subprocess is used only to manage the provided Java test server.",
        "B603": "Java receives a fixed argument list, an explicit executable and no shell.",
    }
    unexpected_bandit = [
        item for item in data["results"] if item["test_id"] not in allowed
    ]
    summary = [
        "# Additional analysis of tests\n",
        "These are diagnostic scans without rule exclusions. Full raw output is in "
        "`reports/after/`. Expected findings are classified explicitly; new kinds fail CI.\n",
        f"Vulture exit code: {vulture.returncode}; findings: {len(vulture.stdout.splitlines())}.\n",
        "Only mock `return_value`/`side_effect`/`text` and the pytest autouse fixture may remain. "
        "Actual unused assignments and the `activeSession` typo were fixed.\n",
        f"Bandit exit code: {bandit.returncode}; findings: {len(data['results'])}.\n",
        "| Rule | Count | Explanation |\n| --- | ---: | --- |",
    ]
    summary.extend(
        f"| {rule} | {count} | {allowed.get(rule, 'UNEXPECTED')} |"
        for rule, count in sorted(counts.items())
    )
    failed = (
        vulture.returncode not in (0, 3)
        or bool(vulture.stderr)
        or bool(unexpected_vulture)
        or bandit.returncode not in (0, 1)
        or bool(data.get("errors"))
        or bool(unexpected_bandit)
    )
    summary.append(
        f"\nClassification: {'FAILED' if failed else 'all findings explained'}.\n"
    )
    summary.extend(unexpected_vulture)
    summary.extend(json.dumps(item) for item in unexpected_bandit)
    report = "\n".join(summary)
    (ROOT / "reports" / "test-analysis.md").write_text(report, encoding="utf-8")
    print(report)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
