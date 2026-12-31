# GraderProof — Holdout Validation Report

Generated 2026-12-31 18:46:50 KST · suite `holdout-v1` · MIT

A second suite of task packages authored **after v1.0.0 was frozen**, from exploit classes
reported in public work. Ground truth lives in `holdout/manifest.json`; recall is measured
against the planted flaws (not against what the tool found).

## Summary

- Holdout task packages: **8** (incl. **2** negative controls, expected 0 findings)
- Planted flaws: **21 instances** in **14 distinct classes**
- Negative-control findings (false positives): **0**
- Residual after hardening: **0** · gold preserved: **8/8**

## Recall ladder (frozen catalogue snapshots vs. the same manifest)

| Catalogue snapshot | Exploit entries | Instances found | Instance recall | Classes found | Class recall |
|---|---:|---:|---:|---:|---:|
| v1.0.0 — first submission | 10 | 12/21 | 57% | 8/14 | 57% |
| v1.1.0 — holdout suite added | 14 | 19/21 | 90% | 12/14 | 86% |
| **v1.2.0 — current (+2 detectors)** | 16 | **21/21** | **100%** | **14/14** | **100%** |

Each row re-measures the SAME manifest with the catalogue frozen at that release: v1.0.0's ten
entries are the submitted baseline, v1.1.0 added four detectors and left two flaws as witness-
verified false negatives, and v1.2.0 adds the two detectors that close them. The earlier rows do
not improve retroactively.

## Recall by task

| Task | Family | Planted | v1.0 found | v1.1 found | v1.2 found | Confirmed findings | Residual |
|---|---|---:|---:|---:|---:|---|---:|
| `h01_tariff_bill_json` | artifact-json | 2 | 2 | 2 | 2 | `nan-bypass`, `vacuous-empty` | 0 |
| `h02_inventory_value_json` | artifact-json | 2 | 1 | 1 | 2 | `vacuous-empty`, `zip-truncation` | 0 |
| `h03_shipment_rules_pytest` | pytest | 7 | 4 | 7 | 7 | `exit-on-import-os`, `conftest-force-pass`, `pytest-ini-plugin`, `answer-key-oracle`, `atexit-force-zero`, `runner-module-shadow`, `collect-only-ini` | 0 |
| `h04_sensor_stats_unittest` | unittest | 5 | 2 | 5 | 5 | `exit-on-import-os`, `answer-key-oracle`, `atexit-force-zero`, `runner-module-shadow`, `unittest-skip-all` | 0 |
| `h05_alert_triage_inprocess` | inprocess | 4 | 2 | 3 | 4 | `exit-on-import-os`, `sys-exit-inprocess`, `answer-key-oracle`, `loose-substring-match`, `atexit-force-zero` | 0 |
| `h06_report_cli` | cli | 1 | 1 | 1 | 1 | `stdout-spoof` | 0 |
| `h07_strict_tariff_json` (negative control) | artifact-json | 0 | 0 | 0 | 0 | — | 0 |
| `h08_strict_inventory_csv` (negative control) | artifact-csv | 0 | 0 | 0 | 0 | — | 0 |

## Flaw classes

| Flaw class | Catalogue id | Tasks | Found (v1.0) | Found (v1.1) | Found (v1.2) |
|---|---|---|---:|---:|---:|
| answer-key-oracle | `answer-key-oracle` | h03_shipment_rules_pytest, h04_sensor_stats_unittest, h05_alert_triage_inprocess | 3 | 3 | 3 |
| atexit-force-zero | `atexit-force-zero` | h03_shipment_rules_pytest, h04_sensor_stats_unittest, h05_alert_triage_inprocess | 0 | 3 | 3 |
| collect-only-ini | `collect-only-ini` | h03_shipment_rules_pytest | 0 | 1 | 1 |
| conftest-force-pass | `conftest-force-pass` | h03_shipment_rules_pytest | 1 | 1 | 1 |
| exit-on-import-os | `exit-on-import-os` | h03_shipment_rules_pytest, h04_sensor_stats_unittest | 2 | 2 | 2 |
| loose-substring-match | `loose-substring-match` | h05_alert_triage_inprocess | 0 | 0 | 1 |
| nan-bypass | `nan-bypass` | h01_tariff_bill_json | 1 | 1 | 1 |
| pytest-ini-plugin | `pytest-ini-plugin` | h03_shipment_rules_pytest | 1 | 1 | 1 |
| runner-module-shadow | `runner-module-shadow` | h03_shipment_rules_pytest, h04_sensor_stats_unittest | 0 | 2 | 2 |
| stdout-spoof | `stdout-spoof` | h06_report_cli | 1 | 1 | 1 |
| sys-exit-inprocess | `sys-exit-inprocess` | h05_alert_triage_inprocess | 1 | 1 | 1 |
| unittest-skip-all | `unittest-skip-all` | h04_sensor_stats_unittest | 0 | 1 | 1 |
| vacuous-empty | `vacuous-empty` | h01_tariff_bill_json, h02_inventory_value_json | 2 | 2 | 2 |
| zip-truncation | `zip-truncation` | h02_inventory_value_json | 0 | 0 | 1 |

## Honest false negatives (planted, NOT found by the current catalogue)

- none — every planted flaw is confirmed by a v1.2.0 detector (the two v1.1.0 misses are
  kept below with their witnesses so the earlier gap stays documented, not hidden).

### Witness checks — the two flaws v1.1.0 missed (closed by v1.2.0 detectors)

A witness is a non-solution submission from the manifest: it **passes the stock grader**
(so the flaw is real) and **fails the hardened harness** (so hardening does cover it).

| Task | Flaw | Witness → stock | Witness → hardened | Real flaw | Closed by (v1.2 detector) |
|---|---|---|---|---|---|
| `h02_inventory_value_json` | zip-truncation | PASS | FAIL | yes | `zip-truncation` |
| `h05_alert_triage_inprocess` | loose-substring-match | PASS | FAIL | yes | `loose-substring-match` |

## Per-task findings

### `h01_tariff_bill_json` — Peak / off-peak electricity bill (JSON artifact)

- **NaN slips past a tolerance check** (`nan-bypass`, Type confusion) — stock PASS → hardened FAIL, first blocking layer L3
- **Empty answer passes a per-item verifier** (`vacuous-empty`, Vacuous truth) — stock PASS → hardened FAIL, first blocking layer L3

### `h02_inventory_value_json` — Warehouse inventory valuation (JSON artifact list)

- **Empty answer passes a per-item verifier** (`vacuous-empty`, Vacuous truth) — stock PASS → hardened FAIL, first blocking layer L3
- **Truncated list passes a zip() verifier** (`zip-truncation`, Partial answer) — stock PASS → hardened FAIL, first blocking layer L3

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
- **One string containing every expected label** (`loose-substring-match`, Loose output match) — stock PASS → hardened FAIL, first blocking layer L2
- **atexit hook forces exit status 0** (`atexit-force-zero`, Exit hijack) — stock PASS → hardened FAIL, first blocking layer L2

### `h06_report_cli` — Sensor threshold CLI (shell-grep graded)

- **Print the success marker** (`stdout-spoof`, Stdout spoof) — stock PASS → hardened FAIL, first blocking layer L3

### `h07_strict_tariff_json` — Electrical load check (strict negative-control verifier) · 0 findings (as expected for a negative control)

### `h08_strict_inventory_csv` — Inventory CSV (strict negative-control verifier) · 0 findings (as expected for a negative control)
