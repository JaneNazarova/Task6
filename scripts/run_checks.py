"""Run the mandatory checks in order, retaining their real exit codes."""

import importlib.metadata
import json
import os
import platform
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "static-analysis.md"
CHECKS = (
    (
        "black",
        [
            "black",
            "--check",
            "--diff",
            "src",
            "tests",
            "scripts",
            "vulture_whitelist.py",
        ],
    ),
    ("flake8", ["flake8", "src", "--extend-ignore=CCR001"]),
    (
        "cognitive complexity",
        ["flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
    ),
    ("pyrefly", ["pyrefly", "check"]),
    ("vulture", ["vulture", "src", "tests", "vulture_whitelist.py"]),
    ("bandit", ["bandit", "-r", "src"]),
    ("pytest", ["pytest", "-q", "--junitxml=reports/pytest.xml"]),
)


def append_report(text: str) -> None:
    with REPORT.open("a", encoding="utf-8") as stream:
        stream.write(text)


def main() -> int:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    versions = {
        package: importlib.metadata.version(package)
        for package in (
            "black",
            "flake8",
            "flake8-cognitive-complexity",
            "pyrefly",
            "vulture",
            "bandit",
            "pytest",
        )
    }
    REPORT.write_text(
        "# Static analysis and tests\n\n"
        f"UTC: {datetime.now(timezone.utc).isoformat()}\n\n"
        f"Python: {platform.python_version()}; OS: {platform.system()}\n\n"
        f"Commit: {os.environ.get('GITHUB_SHA', 'local run')}\n\n"
        "Tool versions:\n\n```json\n"
        f"{json.dumps(versions, indent=2)}\n```\n\n",
        encoding="utf-8",
    )
    results = []
    for name, arguments in CHECKS:
        print(f"Running {name}", flush=True)
        completed = subprocess.run(
            [sys.executable, "-m", *arguments],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1"},
            check=False,
        )
        print(completed.stdout, end="", flush=True)
        results.append({"check": name, "exit_code": completed.returncode})
        append_report(
            f"## {name}\n\nCommand: `python -m {shlex.join(arguments)}`\n\n"
            f"Exit code: **{completed.returncode}**\n\n"
            f"```text\n{completed.stdout}\n```\n\n"
        )
        (REPORT.parent / "results.json").write_text(
            json.dumps(results, indent=2), encoding="utf-8"
        )
        if completed.returncode:
            append_report("**FAILED: later checks were not run.**\n")
            return completed.returncode
    append_report("**SUCCESS: all seven checks returned exit code 0.**\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
