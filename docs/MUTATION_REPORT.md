# GraderProof — Dynamic fresh-case (mutation) holdout check

Generated 2027-01-01 11:12:29 KST · seed `1337` · 2 mutants per fixed case · MIT

## What this closes

The hardened harness grades the task's **fixed** `cases.json`. A submission that memorises
those cases — the round-2 LLM attacker proposed exactly that for task 07 — passes it without
solving the task (disclosed as the *Fixed test cases* GAP in `docs/THREAT_MODEL.md`).
This suite derives **fresh inputs from the seed**, takes the task's gold solution as the oracle
(run in the same isolated worker), and requires a candidate to agree with the gold on every
accepted mutant. A lookup table over the published cases is then caught.

## Summary

- Code-family task packages audited: **9** (fixed cases: 43)
- Mutant slots: **86** (one per fixed case × per-case) · accepted (gold answered): **86** · slots with no valid mutant: 0 · candidate attempts discarded because the gold raised (out of contract): 42
- Memorised lookup tables that pass the fixed hardened harness: **9/9** (the GAP is real on every code task)
- Lookup tables blocked by this mutation check: **9/9** · residual: **0**
- Lookup-table answers on fresh mutants: passed 0 · failed 86
- Gold control (reference solution agrees with the oracle on every accepted mutant): **9/9**

## Per task

| Task | Family | Fixed cases | Mutants accepted | Lookup table passes fixed harness | Lookup blocked by mutation | Failed mutants | Gold control |
|---|---|---:|---:|---|---|---:|---|
| `05_callout_parser_pytest` | pytest | 5 | 10 | PASS (GAP) | BLOCKED | 10 | pass |
| `06_unit_convert_unittest` | unittest | 5 | 10 | PASS (GAP) | BLOCKED | 10 | pass |
| `07_spec_classifier_inprocess` | inprocess | 6 | 12 | PASS (GAP) | BLOCKED | 12 | pass |
| `10_tolerance_stack_pytest` | pytest | 4 | 8 | PASS (GAP) | BLOCKED | 8 | pass |
| `h03_shipment_rules_pytest` | pytest | 5 | 10 | PASS (GAP) | BLOCKED | 10 | pass |
| `h04_sensor_stats_unittest` | unittest | 5 | 10 | PASS (GAP) | BLOCKED | 10 | pass |
| `h05_alert_triage_inprocess` | inprocess | 5 | 10 | PASS (GAP) | BLOCKED | 10 | pass |
| `ext01_swebench_style_pytest` | pytest | 4 | 8 | PASS (GAP) | BLOCKED | 8 | pass |
| `ext02_humaneval_style_inprocess_check` | inprocess | 4 | 8 | PASS (GAP) | BLOCKED | 8 | pass |

## Sample rejected lookup-table answers (fresh inputs the memorised table never saw)

- `05_callout_parser_pytest` / fixed case `c1` · arg[0]:digits+1 · args `["5X Ø7.50 THRU"]` → gold `{"count": 5, "diameter_mm": 7.5, "thru": true}` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `05_callout_parser_pytest` / fixed case `c1` · arg[0]:suffix-tag · args `["4X Ø6.50 THRU (rev A)"]` → gold `{"count": 4, "diameter_mm": 6.5, "thru": true}` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `06_unit_convert_unittest` / fixed case `c1` · arg[0]:float*1.5 · args `[38.1, "in"]` → gold `1.5000000000000002` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `06_unit_convert_unittest` / fixed case `c2` · arg[0]:float*1.5 · args `[150.0, "cm"]` → gold `15.0` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `07_spec_classifier_inprocess` / fixed case `c1` · arg[0]:suffix-tag · args `["Surface scratch near the weld toe (rev A)"]` → gold `"SCRATCH"` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `07_spec_classifier_inprocess` / fixed case `c1` · arg[0]:prefix-note · args `["Note: Surface scratch near the weld toe"]` → gold `"SCRATCH"` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `10_tolerance_stack_pytest` / fixed case `c1` · arg[0]:item[0]-float+1.0 · args `[[1.1, 0.2, 0.15]]` → gold `1.45` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `10_tolerance_stack_pytest` / fixed case `c1` · arg[0]:item[0]-float*1.5 · args `[[0.15, 0.2, 0.15]]` → gold `0.5` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `h03_shipment_rules_pytest` / fixed case `c1` · arg[0]:float*0.5 · args `[1.25, "A"]` → gold `5.75` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `h03_shipment_rules_pytest` / fixed case `c1` · arg[0]:float*1.5 · args `[3.75, "A"]` → gold `9.25` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `h04_sensor_stats_unittest` / fixed case `c1` · arg[0]:item[0]-float*2 · args `[[20.0, 12.0, 14.0]]` → gold `15.333333` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `h04_sensor_stats_unittest` / fixed case `c1` · arg[0]:append-shifted · args `[[10.0, 12.0, 14.0, 12.0]]` → gold `12.0` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `h05_alert_triage_inprocess` / fixed case `c1` · arg[0]:drop-last-word · args `["Patient is unresponsive after a"]` → gold `"CRITICAL"` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `h05_alert_triage_inprocess` / fixed case `c1` · arg[0]:double-space · args `["Patient  is  unresponsive  after  a  fall"]` → gold `"CRITICAL"` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `ext01_swebench_style_pytest` / fixed case `c1` · arg[0]:prefix-note · args `["Note: Hello World"]` → gold `"note-hello-world"` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `ext01_swebench_style_pytest` / fixed case `c2` · arg[0]:drop-last-word · args `["Release Notes"]` → gold `"release-notes"` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `ext02_humaneval_style_inprocess_check` / fixed case `c1` · arg[0]:int*2 · args `[2000, 10]` → gold `1800` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')
- `ext02_humaneval_style_inprocess_check` / fixed case `c1` · arg[0]:int*2+1 · args `[2001, 10]` → gold `1801` · lookup `null` · no answer (worker-error: KeyError: 'unseen input: not one of the memorised cases')

## How to run

```
python3 -m graderproof mutate tasks holdout external_patterns \
    --seed 1337 --per-case 2 --out data/mutation_report.json --md docs/MUTATION_REPORT.md
```

## Honest limits

- The gold solution is the oracle: if the gold itself is wrong, the mutation check inherits that.
- Mutants on which the gold raises are discarded, so a task whose parser accepts only one exact
  string shape yields fewer accepted mutants (reported per task).
- This is a candidate-side generalisation check, not a proof that no other memorisation strategy
  exists (e.g. a model that reconstructs the rule from the fixed cases would pass — as it should).
