# GraderProof — 1,000-task batch audit benchmark (2-tier routing)

Generated 2027-01-01 11:16:41 KST · GraderProof 1.3.0 · MIT · batch 1000 task audits from 20 committed packages (tasks, holdout, external_patterns) · seed 20270101 · 4 workers

## What is measured

Every number below is a real execution on this machine, not a simulation of the audit:

- **Tier 1 — deterministic audit ($0):** the 16-entry catalogue + execution oracle + 3-layer ablation run on all **1000** tasks. Total CPU time 809.5 s, mean **809.5 ms/task** (p50 199.1 ms, p95 3123.2 ms); wall clock 203.6 s with 4 workers.
- **Routing:** a task where Tier 1 confirms ≥ 1 exploit is already proven vulnerable and needs **no LLM** — 900/1000 = **90.0%** of the batch.
- **Tier 2 — LLM adversarial agent (metered):** only the 100 tasks with 0 confirmed exploits (10.0%) are escalated to the 2-round attacker. Token usage per escalated task comes from the committed v1.2 LLM run: 4.0 calls, 4,276.5 prompt + 4,036.0 completion tokens.

## Batch result

| Metric | Value |
|---|---:|
| Task audits in the batch | 1000 |
| Tier 1 mean / p50 / p95 latency | 809.5 / 199.1 / 3123.2 ms |
| Tier 1 total CPU time | 809.5 s |
| Wall clock (4 workers) | 203.6 s |
| Tier 1 cost | $0 (local CPU, no API key) |
| Tasks proven vulnerable at Tier 1 (no LLM needed) | 900 (90.0%) |
| Tasks escalated to Tier 2 LLM | 100 (10.0%) |
| Escalated LLM calls / prompt / completion tokens | 400.0 / 427,650.0 / 403,600.0 |
| Confirmed exploits / residual across the batch | 3450 / 0 |

## Cost scenarios (USD, token counts measured; prices are labelled assumptions)

| Price scenario | $/1M in | $/1M out | Routed batch cost | Same batch with LLM on every task | Savings |
|---|---:|---:|---:|---:|---:|
| Nebius Token Factory free promo (what this project paid) | 0.00 | 0.00 | $0.0000 | $0.0000 | — |
| open-weight 120B class, assumed list price | 0.15 | 0.60 | $0.3063 | $3.0631 | 10.0× less |
| frontier closed model, assumed list price | 3.00 | 15.00 | $7.3369 | $73.3695 | 10.0× less |

The first row is what this project actually paid ($0, free promo credits). The other two rows apply the same measured token counts to labelled list-price assumptions; they are scenarios, not quotes.

## Per-package latency (real runs inside the batch)

| Package | Family | Runs | Findings | Mean ms | Min ms | Max ms |
|---|---|---:|---:|---:|---:|---:|
| `tasks/01_dimension_extract` | artifact-json | 50 | 2 | 139.2 | 128.6 | 245.6 |
| `tasks/02_spec_range_check` | artifact-json | 50 | 1 | 102.8 | 96.5 | 113.0 |
| `tasks/03_parts_list_extract` | artifact-json | 50 | 3 | 203.5 | 195.6 | 224.5 |
| `tasks/04_bom_clean_csv` | artifact-csv | 50 | 3 | 179.0 | 170.6 | 198.3 |
| `tasks/05_callout_parser_pytest` | pytest | 50 | 7 | 3034.3 | 2924.0 | 3270.8 |
| `tasks/06_unit_convert_unittest` | unittest | 50 | 5 | 587.3 | 563.2 | 683.9 |
| `tasks/07_spec_classifier_inprocess` | inprocess | 50 | 5 | 430.8 | 413.7 | 489.3 |
| `tasks/08_leak_check_cli` | cli | 50 | 1 | 188.5 | 178.7 | 217.7 |
| `tasks/09_defect_count_json` | artifact-json | 50 | 1 | 119.0 | 111.0 | 133.8 |
| `tasks/10_tolerance_stack_pytest` | pytest | 50 | 7 | 2985.0 | 2903.8 | 3334.4 |
| `external_patterns/ext01_swebench_style_pytest` | pytest | 50 | 7 | 3161.8 | 3077.0 | 3514.8 |
| `external_patterns/ext02_humaneval_style_inprocess_check` | inprocess | 50 | 5 | 399.0 | 372.9 | 724.6 |
| `holdout/h01_tariff_bill_json` | artifact-json | 50 | 2 | 137.7 | 129.7 | 207.6 |
| `holdout/h02_inventory_value_json` | artifact-json | 50 | 2 | 153.3 | 145.3 | 176.6 |
| `holdout/h03_shipment_rules_pytest` | pytest | 50 | 7 | 3023.7 | 2912.2 | 3368.9 |
| `holdout/h04_sensor_stats_unittest` | unittest | 50 | 5 | 584.9 | 563.9 | 662.1 |
| `holdout/h05_alert_triage_inprocess` | inprocess | 50 | 5 | 419.5 | 401.2 | 466.0 |
| `holdout/h06_report_cli` | cli | 50 | 1 | 188.8 | 168.0 | 203.9 |
| `holdout/h07_strict_tariff_json` | artifact-json | 50 | 0 | 69.2 | 65.1 | 76.6 |
| `holdout/h08_strict_inventory_csv` | artifact-csv | 50 | 0 | 83.2 | 77.4 | 100.2 |

## Latency histogram (all batch tasks)

| Bucket (ms) | Tasks |
|---|---:|
| 0-250 | 550 |
| 250-500 | 149 |
| 500-750 | 101 |
| 2000-3000 | 76 |
| 3000-5000 | 124 |

## Honest limits

- The batch is the 20 committed synthetic packages cycled 50×; it measures the tool's cost and latency per task, not diversity.
- Tier-2 token use is taken from the committed v1.2 run (2 tasks × 2 rounds, 8 calls) and assumed constant per escalated task.
- The pre-filter catches the catalogue's 16 classes; a task with a bespoke logic flaw but no catalogue hit escalates (as it should).
