# Static analysis and tests

UTC: 2026-12-13T20:37:46.516856+00:00

Python: 3.14.0; OS: Windows

Commit: local run

Tool versions:

```json
{
  "black": "26.12.0",
  "flake8": "7.5.0",
  "flake8-cognitive-complexity": "0.1.0",
  "pyrefly": "1.5.3",
  "vulture": "2.16",
  "bandit": "1.9.4",
  "pytest": "8.1.1"
}
```

## black

Command: `python -m black --check --diff src tests scripts vulture_whitelist.py`

Exit code: **0**

```text
All done! ✨ 🍰 ✨
20 files would be left unchanged.

```

## flake8

Command: `python -m flake8 src --extend-ignore=CCR001`

Exit code: **0**

```text

```

## cognitive complexity

Command: `python -m flake8 src --select=CCR001 --max-cognitive-complexity=7`

Exit code: **0**

```text

```

## pyrefly

Command: `python -m pyrefly check`

Exit code: **0**

```text
 INFO Checking project configured at `C:\1файлы\3 курс\Обеспечение качества тестирования\дз6\Task 6\pyrefly.toml`
 INFO 0 errors

```

## vulture

Command: `python -m vulture src tests vulture_whitelist.py`

Exit code: **0**

```text

```

## bandit

Command: `python -m bandit -r src`

Exit code: **0**

```text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.14.0
Run started:2026-12-13 20:37:55.469129+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 561
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):

```

## pytest

Command: `python -m pytest -q --junitxml=reports/pytest.xml`

Exit code: **0**

```text
........................................................................ [ 63%]
..........................................                               [100%]
- generated xml file: C:\1файлы\3 курс\Обеспечение качества тестирования\дз6\Task 6\reports\pytest.xml -
114 passed in 16.15s

```

**SUCCESS: all seven checks returned exit code 0.**
