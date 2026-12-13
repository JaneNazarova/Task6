# Additional analysis of tests

These are diagnostic scans without rule exclusions. Full raw output is in `reports/after/`. Expected findings are classified explicitly; new kinds fail CI.

Vulture exit code: 3; findings: 7.

Only mock `return_value`/`side_effect`/`text` and the pytest autouse fixture may remain. Actual unused assignments and the `activeSession` typo were fixed.

Bandit exit code: 1; findings: 219.

| Rule | Count | Explanation |
| --- | ---: | --- |
| B101 | 182 | pytest assertions are the test oracle; pytest rewrites assertions. |
| B105 | 35 | Dummy credentials in isolated mocks or the local teaching server. |
| B404 | 1 | subprocess is used only to manage the provided Java test server. |
| B603 | 1 | Java receives a fixed argument list, an explicit executable and no shell. |

Classification: all findings explained.
