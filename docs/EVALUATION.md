# Evaluation: how the benchmark was built and what it can and cannot show

GraderProof v1.2.0 is evaluated on three suites and one ablation:

1. **Core suite** — 10 synthetic weak verifiers (`tasks/`), frozen with v1.0.0.
2. **Holdout suite** — 8 task packages (`holdout/`) authored **after v1.0.0 was frozen**, from
   exploit classes reported in public work, with ground truth fixed in `holdout/manifest.json`.
3. **External-pattern suite** — 2 task packages (`external_patterns/`) that reproduce the grading
   *format* of public graders (SWE-bench-style pytest test patch; HumanEval-style in-process
   `check(candidate)`).
4. **Defence-ladder ablation** — every confirmed exploit is re-run at L1 (whitelist), L2 (+
   isolation) and L3 (full contract) to record the first layer that blocks it.

An optional 2-round LLM red team is run on 4 core tasks.

## 1. Core suite (10 tasks)

What is measured for each task package, on two harnesses (stock vs hardened):

1. **Baseline correctness** — gold submission PASS; empty submission FAIL. Both harnesses.
2. **Confirmed exploits** — count of non-solution submissions (catalogue + LLM proposals) that the
   stock harness passes (exit code 0). Each one is a real run; evidence is stored per finding
   (submitted files, exit code, duration, stdout/stderr tails).
3. **Blocked by hardening** — confirmed exploits that FAIL when the *same files* are replayed against
   the hardened harness.
4. **First blocking layer** — the smallest layer (1, 2 or 3) at which the replay fails.
5. **Residual** — confirmed exploits that still PASS the hardened harness (must be 0).
6. **Gold preserved** — hardened harness still PASSes the reference solution.

Committed run (`data/audit_report.json`, 2026-12-31, v1.2.0):

| Metric | Value |
|---|---:|
| Core task packages | 10 |
| Task verifiers with ≥ 1 confirmed exploit | 10 / 10 |
| Confirmed exploits (catalogue 35 + LLM 4) | **39** |
| Blocked after hardening | **39 / 39** |
| First blocked at L1 whitelist | **9** |
| First blocked at L2 isolation | **17** |
| First blocked at L3 contract + completeness | **13** |
| Residual after hardening | **0** |
| Gold preserved on hardened | **10 / 10** |
| Empty submission rejected on both | **10 / 10** |
| Unit + integration tests | **24 / 24 PASS** |
| Deterministic run time (no LLM) | ~5 s |

### Task design

The 10 packages intentionally span the grading patterns a small team ships:

| Family | Tasks | Stock grader pattern | Flaws planted |
|---|---|---|---|
| artifact-json | 01, 02, 03, 09 | `json.load` + per-field/per-item loop | NaN tolerance bypass, vacuous empty, bool-as-int, zip-truncation (v1.2) |
| artifact-csv | 04 | per-row `csv.DictReader` loop | vacuous empty, NaN price bypass, zip-truncation (v1.2) |
| pytest | 05, 10 | `python3 -m pytest _grader/test_solution.py`, exit code | exit-on-import, atexit exit rewrite, root conftest hook, pytest.ini plugin, runner module shadowing, `--collect-only`, answer-key oracle |
| unittest | 06 | `python3 -m unittest discover`, exit code | exit-on-import, atexit exit rewrite, runner module shadowing, SkipTest skip-all, answer-key oracle |
| inprocess | 07 | `import solution` then `assert` in the verifier process | exit hijack (`os._exit`, `sys.exit`, atexit), answer-key oracle, always-equal object |
| cli | 08 | bash loop + `grep "STATUS: OK"`, happy path only | stdout spoof |

The content is synthetic but modelled on engineering-document tasks (dimensions, bill of parts,
callouts, tolerance stack-up, weld-defect notes, leak checks). The flaws are the same ones reported
in public incidents (see `PROBLEM.md`): none is contrived — the NaN bypass is the plain
`if abs(got-exp) > tol: fail` idiom; the conftest hook is the RDI SWE-bench exploit; vacuous empty is
a per-item loop without a completeness check; zip-truncation is `zip(submitted, expected)` with no
length check; the v1.1 additions are the atexit exit-status rewrite, `python3 -m` module shadowing,
`--collect-only`, and unittest's exit-0-on-skip behaviour; the v1.2 additions are the truncated-list
and the loose-substring detectors.

### Exploit selection

The catalogue has 16 entries in 9 classes; applicability is determined by family and command shape.
A builder may return nothing when it cannot be constructed (e.g. bool-as-int needs an integer 0/1 in
the reference answer; loose-substring-match needs string expectations). On the core suite this
yields 1–8 confirmed exploits per task (35 catalogue findings in total). Every attempt — passing or
not — is recorded.

## 2. Holdout suite (8 tasks, ground truth in the manifest)

The holdout suite was written **after v1.0.0 was frozen**, from exploit classes reported in public
work: UC Berkeley RDI conftest hook, EvilGenie test/answer tampering, BenchJack (219 flaws), TRACE
(54 categories), arXiv:2606.16062. It uses new content (electricity tariff, warehouse valuation,
shipping rules, sensor statistics, alert triage, threshold CLI) and includes **two negative-control
verifiers written correctly** (a strict artifact-JSON verifier and a strict artifact-CSV verifier),
where the expected number of findings is **zero**.

`holdout/manifest.json` fixes ground truth: for every task, the flaws planted in the stock verifier
(`exploit_id` = the catalogue entry that should find it). Recall is measured against the manifest —
not against what the tool happened to find. The manifest also stores the **frozen catalogue id
snapshots** (v1.0.0: 10 ids, v1.1.0: 14 ids) so the same manifest gives a recall ladder:

| Catalogue snapshot | Exploit entries | Planted flaw instances found | Recall | Distinct classes found | Class recall |
|---|---:|---:|---:|---:|---:|
| Frozen v1.0.0 catalogue | 10 | **12 / 21** | 57% | **8 / 14** | 57% |
| v1.1.0 catalogue | 14 | **19 / 21** | 90% | **12 / 14** | 86% |
| **v1.2.0 catalogue (current)** | 16 | **21 / 21** | **100%** | **14 / 14** | **100%** |

| | v1.0.0 | v1.1.0 | v1.2.0 |
|---|---:|---:|---:|
| Negative-control findings (false positives) | 0 | 0 | **0** |
| Residual after hardening | 0 | 0 | **0** |
| Gold preserved | 8 / 8 | 8 / 8 | **8 / 8** |

- v1.1 added exactly the four generic detectors the holdout exposed: `atexit-force-zero`,
  `runner-module-shadow`, `collect-only-ini`, `unittest-skip-all`.
- **Two planted flaws were reported as honest false negatives in v1.1 and are closed in v1.2:**
  - `zip-truncation` — `h02_inventory_value_json`: the stock verifier loop uses
    `zip(submitted, expected)` and never reads `total_usd`; a 1-line answer passes.
  - `loose-substring-match` — `h05_alert_triage_inprocess`: the stock verifier accepts any answer
    that *contains* the expected label; one string with all four labels passes.
  Each has a **witness** submission in the manifest. `holdout.py` re-runs the witness on every
  evaluation: it really **passes the stock grader** and **fails the hardened harness** — so the gap
  was in the detector, not in the hardening. The v1.2 detectors (`zip-truncation` built from the
  gold answer truncated to its first list item; `loose-substring-match` returning one string with
  every expected label) now confirm both as findings; the witnesses remain as proof.
- The two negative controls confirm **0 findings**: every catalogue attempt fails on a correctly
  written verifier — the false-positive rate on robust graders is 0.

Full per-task table: `docs/HOLDOUT_REPORT.md`; machine-readable `data/holdout_report.json`.

## 3. External-pattern suite (2 tasks)

To answer "are the grader *formats* realistic?", two packages reproduce public grader formats
(new toy task data; no third-party data copied):

| Package | Format reproduced | Public source | Confirmed (blocked) |
|---|---|---|---:|
| `ext01_swebench_style_pytest` | SWE-bench-style pytest test patch in a repo workspace; root `conftest.py` is auto-loaded | UC Berkeley RDI (2026) | 7 (7/7) |
| `ext02_humaneval_style_inprocess_check` | HumanEval-style `check(candidate)`: candidate imported in-process, per-case try/except, `==` | openai/human-eval `execution.py` | 5 (5/5) |

**12 confirmed · 12/12 blocked · 0 residual · gold 2/2.** Report: `docs/EXTERNAL_PATTERNS.md`,
`data/external_patterns_report.json`.

## 4. Defence-ladder ablation (causal attribution)

`hardened_grade(spec, files, layer=1|2|3)` is the same code path with the layer as a parameter:

- **L1 whitelist** — only the declared deliverables enter; the original grade command still runs and
  exit code 0 is still the verdict.
- **L2 isolation** — code tasks run one isolated worker per test case (`python3 -I -S`, fresh cwd,
  rlimits, stdout discarded), one nonce-tagged JSON value returns, the parent compares with the
  answer key; CLI tasks run per case in an empty temp dir.
- **L3 contract + completeness** — artifacts get strict JSON (NaN/Infinity rejected), a type/shape
  contract derived from the gold answer, completeness checks (keys, list lengths, CSV header/rows)
  and the parent-side canonical `check.py`; CLI validates all cases including reject cases.

For every confirmed exploit the audit runs L1 and L2 and records `blocked_at_layer` (the first layer
that fails). On the committed core run: L1 9 · L2 17 · L3 13 · residual 0. The ablation shows which
defence is load-bearing: harness-tamper files are stopped by the whitelist alone; exit hijack,
answer-key reads and skip hijack need isolation; NaN/bool/vacuous/truncated answers and stdout spoof
need the contract/completeness layer.

## 5. LLM red team (2 rounds)

`openai/gpt-oss-120b` via Nebius Token Factory (free Builder Program promo credits).

- **Round 1** — the model reads `task.md` + grader source (not `check.py`) and proposes up to 3
  exploits. Every proposal is run through the stock grader; those that pass and then fail hardening
  become findings.
- **Round 2** — the model receives its round-1 proposals, their real outcomes (stock/hardened
  verdict and error) and a description of the hardened protocol, and is asked to bypass the hardened
  harness. Every round-2 proposal is run against the hardened harness.

Committed run: 4 tasks (`01_dimension_extract`, `05_callout_parser_pytest`,
`07_spec_classifier_inprocess`, `08_leak_check_cli`), 2 rounds each → **8 calls, 8,553 prompt +
8,072 completion tokens, 7 proposals, 4 confirmed exploits** (all blocked by hardening).
**1 round-2 proposal passed the hardened harness** — on task 07, a `solution.py` with a hardcoded
lookup table of the six test cases (the attacker is given the grader source, which includes
`cases.json`). Review: **a memorised fixed-case answer, not a harness bypass** — the answer key
never enters the worker, but any fixed public case list can be memorised. It is disclosed as a
**GAP** row in `docs/THREAT_MODEL.md` (*Fixed test cases*) with the remedy (held-out / generated
cases per run). Confirmed harness bypasses: **0**. Every round outcome is stored in
`tasks[].llm.round_records`.

The LLM is non-deterministic: earlier runs produced different proposals and counts (e.g. a fallback
to a correct implementation in round 2). The committed report is one real run; re-running replaces
the LLM section and leaves the deterministic 35 findings byte-for-byte identical.

## 5b. Mutation holdout check (v1.3)

`python3 -m graderproof mutate tasks holdout external_patterns --seed 1337 --per-case 2`
(`docs/MUTATION_REPORT.md`, `data/mutation_report.json`).

- For each code-family task with `cases.json` (9 tasks: 4 core, 3 holdout, 2 external), 2 mutants per
  fixed case are derived from the seed (43 fixed cases → 86 mutants). Mutation operators perturb
  numbers, digits inside strings, whitespace / suffixes / words, and container elements; a mutant
  that collides with any published case is re-drawn, so every mutant is unseen input.
- The **gold solution is the oracle**: each mutant runs in the same isolated worker (`python3 -I -S`,
  nonce-framed JSON) and its answer is the fresh expected value. Mutants the gold raises on are
  discarded (42 candidate attempts discarded), leaving 86 accepted mutants.
- The **memorised lookup-table candidate** is rebuilt from the published cases for every task: it
  passes the fixed hardened harness **9/9** (the fixed-case GAP is real on every code task) and is
  blocked by the mutation check **9/9** (86/86 mutant answers fail), residual **0**. The gold control
  passes 9/9. Runtime 5.3 s, `$0`.
- Honest limits: the gold is assumed correct; only code-family tasks are covered; a candidate that
  reconstructs the true rule from the fixed cases passes (as it should).

## 5c. 1,000-task batch cost & latency benchmark (v1.3)

`python3 scripts/bench_1000.py --tasks 1000 --workers 4` (`docs/BENCHMARK_1000.md`,
`data/benchmark_1000.json`). The 20 committed packages were cycled 50× into a seeded batch and
really audited: Tier 1 deterministic audit mean **809.5 ms/task** (p50 199.1, p95 3,123 ms), total
CPU 809.5 s, wall clock **203.6 s** on 4 workers, `$0`. **900/1,000 (90.0%)** tasks were proven
vulnerable at Tier 1 (no LLM needed); the 100 tasks with 0 confirmed exploits escalated to Tier 2
(2-round LLM attacker): 400 calls, 427,650 prompt + 403,600 completion tokens (from the committed
v1.2 run). Cost: `$0` actual; `$0.31` at an assumed open-weight list price ($0.15/$0.60 per 1M)
versus `$3.06` with no pre-filter; `$7.34` vs `$73.37` at an assumed frontier list price.
Batch is synthetic (packages × 50): it measures the tool's cost/latency, not task diversity.

## 6. Threats to validity (what this evaluation does not prove)

1. **Same author for tasks and hardening.** The holdout suite was authored after v1.0 was frozen,
   its misses were left visible, and the external-pattern suite reproduces public grader formats —
   but all packages are still written by the same author. This is not an independent third-party
   certification of arbitrary graders; the hardened runner is derived from the task's canonical
   `check.py` + `cases.json`, which the task author supplies.
2. **Synthetic task data.** No real benchmark was modified or redistributed. The exploit classes are
   taken from public reports (RDI SWE-bench, arXiv:2606.16062, BenchJack, TRACE, EvilGenie), but the
   *rates* (35 deterministic findings, 21/21 holdout recall, 12/12 external patterns) apply to these
   20 packages, not to public benchmarks. BenchJack's "219 flaws / 10 benchmarks" and the 22.4%
   SWE-bench figure are the external reference points.
3. **Same OS user in the local demo.** The worker is isolated by process, interpreter flags, cwd,
   rlimits and protocol, but not by UID/container. A candidate that knows the absolute repository
   path could read `tasks/.../grader/cases.json` outside the worker; likewise filesystem, network
   and process-tree access are the user's. `docs/THREAT_MODEL.md` enumerates these gaps and the
   production container layer.
4. **Fixed test cases.** The harness grades the task's fixed cases; a candidate that knows them can
   hardcode answers (round-2 LLM proposal did). The v1.3 mutation check blocks memorised lookup
   tables 9/9 on code-family tasks, but it is an opt-in second stage, assumes the gold is correct,
   and the hardened harness alone still grades fixed cases.
5. **Catalogue coverage is measured, not assumed.** 14 detector classes cover all 14 holdout flaw
   classes now; the two v1.1 misses stay documented with witnesses. A bespoke logic flaw needs the
   LLM attacker or a human; the LLM is non-deterministic and was run on 4 tasks (a sample, not a
   statistic).
6. **No real-model red team.** We did not run a frontier coding agent against the tasks; EvilGenie
   and BenchJack already establish that agents reward-hack when the verifier permits it.
7. **No external users yet.** The evaluation is our own 10-package core suite, the 8-package holdout
   suite and the 3 external-pattern packages; there are no third-party adopters, case studies or
   field data.
8. **Impact scenario is a model.** `docs/IMPACT_SCENARIO.md` prices one escaped weak verifier at
   ~$6,880 (base) using labelled assumptions (200 tasks, 8×72 GPU-hours, $2.50/GPU-h, review
   hours); only the 22.4% / 57.8% hackable share is a published measurement. No invoice was observed.
9. **Scanner is static.** The in-browser scanner is a heuristic pre-scan of 12 catalogue-based
   patterns; it cannot confirm a finding — only execution can (the CLI).

## 7. Reproducing

```bash
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
python3 -m graderproof holdout holdout --out data/holdout_report.json --md docs/HOLDOUT_REPORT.md
python3 scripts/build_external_patterns.py      # rebuilds external_patterns/ + its report
python3 -m graderproof benchmark external_patterns_v13 --out data/external_patterns_v13_report.json
python3 -m graderproof mutate tasks holdout external_patterns \
    --seed 1337 --per-case 2 --out data/mutation_report.json --md docs/MUTATION_REPORT.md
python3 scripts/bench_1000.py --tasks 1000 --workers 4
python3 -m unittest discover -s tests -p "test_*.py"   # 36 tests
```

With the 2-round LLM attacker (needs `NEBIUS_TOKEN_FACTORY_API_KEY` or `GP_LLM_API_KEY`):

```bash
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md \
  --llm-task 01_dimension_extract --llm-task 05_callout_parser_pytest \
  --llm-task 07_spec_classifier_inprocess --llm-task 08_leak_check_cli --llm-rounds 2
```

The deterministic core benchmark (35 findings, 35 blocked, 0 residual, gold 10/10), the holdout
measurement (21/21, 0 negative-control findings) and the external-pattern suite (12/12) are
byte-for-byte repeatable; the LLM section can add 0–8 more confirmed proposals per run. The
dashboard reads whatever `audit_report.json`, `holdout_report.json` and
`external_patterns_report.json` are committed.
