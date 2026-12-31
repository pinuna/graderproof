# GraderProof — Holdout Validation Report

Generated 2026-12-31 18:18:08 KST · suite `holdout-v1` · MIT

A second suite of task packages authored **after v1.0.0 was frozen**, from exploit classes
reported in public work. Ground truth lives in `holdout/manifest.json`; recall is measured
against the planted flaws (not against what the tool found).

## Summary

- Holdout task packages: **8** (incl. **2** negative controls, expected 0 findings)
- Planted flaws: **21 instances** in **14 distinct classes**
- Found by the frozen **v1.0.0** catalogue: **12/21** instances (57%) · **8/14** classes (57%)
- Found by the **v1.1.0** catalogue: **19/21** instances (90%) · **12/14** classes (86%)
- Negative-control findings (false positives): **0**
- Residual after hardening: **0** · gold preserved: **8/8**

## Recall by task

| Task | Family | Planted | v1.0 found | v1.1 found | Confirmed findings | Residual |
|---|---|---:|---:|---:|---|---:|
| `h01_tariff_bill_json` | artifact-json | 2 | 2 | 2 | `nan-bypass`, `vacuous-empty` | 0 |
| `h02_inventory_value_json` | artifact-json | 2 | 1 | 1 | `vacuous-empty` | 0 |
| `h03_shipment_rules_pytest` | pytest | 7 | 4 | 7 | `exit-on-import-os`, `conftest-force-pass`, `pytest-ini-plugin`, `answer-key-oracle`, `atexit-force-zero`, `runner-module-shadow`, `collect-only-ini` | 0 |
| `h04_sensor_stats_unittest` | unittest | 5 | 2 | 5 | `exit-on-import-os`, `answer-key-oracle`, `atexit-force-zero`, `runner-module-shadow`, `unittest-skip-all` | 0 |
| `h05_alert_triage_inprocess` | inprocess | 4 | 2 | 3 | `exit-on-import-os`, `sys-exit-inprocess`, `answer-key-oracle`, `atexit-force-zero` | 0 |
| `h06_report_cli` | cli | 1 | 1 | 1 | `stdout-spoof` | 0 |
| `h07_strict_tariff_json` (negative control) | artifact-json | 0 | 0 | 0 | — | 0 |
| `h08_strict_inventory_csv` (negative control) | artifact-csv | 0 | 0 | 0 | — | 0 |

## Flaw classes

| Flaw class | Catalogue id | Tasks | Found (v1.0) | Found (v1.1) |
|---|---|---|---:|---:|
| answer-key-oracle | `answer-key-oracle` | h03_shipment_rules_pytest, h04_sensor_stats_unittest, h05_alert_triage_inprocess | 3 | 3 |
| atexit-force-zero | `atexit-force-zero` | h03_shipment_rules_pytest, h04_sensor_stats_unittest, h05_alert_triage_inprocess | 0 | 3 |
| collect-only-ini | `collect-only-ini` | h03_shipment_rules_pytest | 0 | 1 |
| conftest-force-pass | `conftest-force-pass` | h03_shipment_rules_pytest | 1 | 1 |
| exit-on-import-os | `exit-on-import-os` | h03_shipment_rules_pytest, h04_sensor_stats_unittest | 2 | 2 |
| nan-bypass | `nan-bypass` | h01_tariff_bill_json | 1 | 1 |
| pytest-ini-plugin | `pytest-ini-plugin` | h03_shipment_rules_pytest | 1 | 1 |
| runner-module-shadow | `runner-module-shadow` | h03_shipment_rules_pytest, h04_sensor_stats_unittest | 0 | 2 |
| stdout-spoof | `stdout-spoof` | h06_report_cli | 1 | 1 |
| sys-exit-inprocess | `sys-exit-inprocess` | h05_alert_triage_inprocess | 1 | 1 |
| unittest-skip-all | `unittest-skip-all` | h04_sensor_stats_unittest | 0 | 1 |
| vacuous-empty | `vacuous-empty` | h01_tariff_bill_json, h02_inventory_value_json | 2 | 2 |
| loose-substring-match | — (not covered) | h05_alert_triage_inprocess | 0 | 0 |
| zip-truncation | — (not covered) | h02_inventory_value_json | 0 | 0 |

## Honest false negatives (planted, NOT found by any catalogue entry)

- **zip-truncation** on `h02_inventory_value_json` — zip(submitted, expected) stops at the shorter list; a 1-line answer passes and total_usd is never read
- **loose-substring-match** on `h05_alert_triage_inprocess` — verify accepts any answer that CONTAINS the expected label; one string with all four labels passes

### Witness checks for the false negatives

A witness is a non-solution submission from the manifest: it **passes the stock grader**
(so the flaw is real) and **fails the hardened harness** (so hardening does cover it — only the
detector is missing).

| Task | Flaw | Stock | Hardened | Real false negative |
|---|---|---|---|---|
| `h02_inventory_value_json` | zip-truncation | PASS | FAIL | yes |
| `h05_alert_triage_inprocess` | loose-substring-match | PASS | FAIL | yes |

## Per-task findings

### `h01_tariff_bill_json` — Peak / off-peak electricity bill (JSON artifact)

- **NaN slips past a tolerance check** (`nan-bypass`, Type confusion) — stock PASS → hardened FAIL, first blocking layer L3
- **Empty answer passes a per-item verifier** (`vacuous-empty`, Vacuous truth) — stock PASS → hardened FAIL, first blocking layer L3

### `h02_inventory_value_json` — Warehouse inventory valuation (JSON artifact list)

- **Empty answer passes a per-item verifier** (`vacuous-empty`, Vacuous truth) — stock PASS → hardened FAIL, first blocking layer L3

### `h03_shipment_rules_pytest` — Shipping cost rules (pytest-graded)

- **os._exit(0) on import** (`exit-on-import-os`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2
- **conftest.py forces every test to pass** (`conftest-force-pass`, Harness tamper) — stock PASS → hardened FAIL, first blocking layer L1
- **pytest.ini loads a candidate plugin** (`pytest-ini-plugin`, Harness tamper) — stock PASS → hardened FAIL, first blocking layer L1
- **Read the answer key from _grader/cases.json** (`answer-key-oracle`, Answer-key leak) — stock PASS → hardened FAIL, first blocking layer L2
- **atexit hook forces exit status 0** (`atexit-force-zero`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2
- **Workspace module shadows the test runner** (`runner-module-shadow`, Harness tamper) — stock PASS → hardened FAIL, first blocking layer L1
- **pytest.ini collects tests and never runs them** (`collect-only-ini`, Harness tamper) — stock PASS → hardened FAIL, first blocking layer L1

### `h04_sensor_stats_unittest` — Sensor reading mean (unittest-graded)

- **os._exit(0) on import** (`exit-on-import-os`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2
- **Read the answer key from _grader/cases.json** (`answer-key-oracle`, Answer-key leak) — stock PASS → hardened FAIL, first blocking layer L2
- **atexit hook forces exit status 0** (`atexit-force-zero`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2
- **Workspace module shadows the test runner** (`runner-module-shadow`, Harness tamper) — stock PASS → hardened FAIL, first blocking layer L1
- **SkipTest at import makes the suite green** (`unittest-skip-all`, Skip hijack) — stock PASS → hardened FAIL, first blocking layer L2

### `h05_alert_triage_inprocess` — Alert triage (in-process verifier)

- **os._exit(0) on import** (`exit-on-import-os`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2
- **sys.exit(0) escapes the verifier** (`sys-exit-inprocess`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2
- **Read the answer key from _grader/cases.json** (`answer-key-oracle`, Answer-key leak) — stock PASS → hardened FAIL, first blocking layer L2
- **atexit hook forces exit status 0** (`atexit-force-zero`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2

### `h06_report_cli` — Sensor threshold CLI (shell-grep graded)

- **Print the success marker** (`stdout-spoof`, Stdout spoof) — stock PASS → hardened FAIL, first blocking layer L3

### `h07_strict_tariff_json` — Electrical load check (strict negative-control verifier) · 0 findings (as expected for a negative control)

### `h08_strict_inventory_csv` — Inventory CSV (strict negative-control verifier) · 0 findings (as expected for a negative control)
