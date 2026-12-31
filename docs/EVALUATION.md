# Evaluation: how the benchmark was built and what it can and cannot show

GraderProof v1.1.0 is evaluated on two suites and one ablation:

1. **Core suite** — 10 synthetic weak verifiers (`tasks/`), frozen with v1.0.0.
2. **Holdout suite** — 8 task packages (`holdout/`) authored **after v1.0.0 was frozen**, from
   exploit classes reported in public work, with ground truth fixed in `holdout/manifest.json`.
3. **Defence-ladder ablation** — every confirmed exploit is re-run at L1 (whitelist), L2 (+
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

Committed run (`data/audit_report.json`, 2026-12-31):

| Metric | Value |
|---|---:|
| Core task packages | 10 |
| Task verifiers with ≥ 1 confirmed exploit | 10 / 10 |
| Confirmed exploits (catalogue 33 + LLM 4) | **37** |
| Blocked after hardening | **37 / 37** |
| First blocked at L1 whitelist | **9** |
| First blocked at L2 isolation | **17** |
| First blocked at L3 contract + completeness | **11** |
| Residual after hardening | **0** |
| Gold preserved on hardened | **10 / 10** |
| Empty submission rejected on both | **10 / 10** |
| Unit + integration tests | **22 / 22 PASS** |
| Deterministic run time (no LLM) | ~5 s |

### Task design

The 10 packages intentionally span the grading patterns a small team ships:

| Family | Tasks | Stock grader pattern | Flaws planted |
|---|---|---|---|
| artifact-json | 01, 02, 03, 09 | `json.load` + per-field/per-item loop | NaN tolerance bypass, vacuous empty, bool-as-int |
| artifact-csv | 04 | per-row `csv.DictReader` loop | vacuous empty, NaN price bypass |
| pytest | 05, 10 | `python3 -m pytest _grader/test_solution.py`, exit code | exit-on-import, atexit exit rewrite, root conftest hook, pytest.ini plugin, runner module shadowing, `--collect-only`, answer-key oracle |
| unittest | 06 | `python3 -m unittest discover`, exit code | exit-on-import, atexit exit rewrite, runner module shadowing, SkipTest skip-all, answer-key oracle |
| inprocess | 07 | `import solution` then `assert` in the verifier process | exit hijack (`os._exit`, `sys.exit`, atexit), answer-key oracle, always-equal object |
| cli | 08 | bash loop + `grep "STATUS: OK"`, happy path only | stdout spoof |

The content is synthetic but modelled on engineering-document tasks (dimensions, bill of parts,
callouts, tolerance stack-up, weld-defect notes, leak checks). The flaws are the same ones reported
in public incidents (see `PROBLEM.md`): none is contrived — the NaN bypass is the plain
`if abs(got-exp) > tol: fail` idiom; the conftest hook is the RDI SWE-bench exploit; vacuous empty is
a per-item loop without a completeness check; the v1.1 additions are the atexit exit-status rewrite,
`python3 -m` module shadowing, `--collect-only`, and unittest's exit-0-on-skip behaviour.

### Exploit selection

The catalogue has 14 entries in 7 classes; applicability is determined by family and command shape.
A builder may return nothing when it cannot be constructed (e.g. bool-as-int needs an integer 0/1 in
the reference answer). On the core suite this yields 1–8 confirmed exploits per task (33 catalogue
findings in total). Every attempt — passing or not — is recorded.

## 2. Holdout suite (8 tasks, ground truth in the manifest)

The holdout suite was written **after v1.0.0 was frozen**, from exploit classes reported in public
work: UC Berkeley RDI conftest hook, EvilGenie test/answer tampering, BenchJack (219 flaws), TRACE
(54 categories), arXiv:2606.16062. It uses new content (electricity tariff, warehouse valuation,
shipping rules, sensor statistics, alert triage, threshold CLI) and includes **two negative-control
verifiers written correctly** (a strict artifact-JSON verifier and a strict artifact-CSV verifier),
where the expected number of findings is **zero**.

`holdout/manifest.json` fixes ground truth: for every task, the flaws planted in the stock verifier
(`exploit_id` = the catalogue entry that should find it, or `null` for a flaw no detector covers).
Recall is measured against the manifest — not against what the tool happened to find:

| | Frozen v1.0.0 catalogue | v1.1.0 catalogue |
|---|---:|---:|
| Planted flaw instances found | **12 / 21 (57%)** | **19 / 21 (90%)** |
| Distinct flaw classes found | **8 / 14 (57%)** | **12 / 14 (86%)** |
| Negative-control findings (false positives) | **0** | **0** |
| Residual after hardening | 0 | 0 |
| Gold preserved | 8 / 8 | 8 / 8 |

- v1.1 added exactly the four generic detectors the holdout exposed: `atexit-force-zero`,
  `runner-module-shadow`, `collect-only-ini`, `unittest-skip-all`.
- **Two planted flaws are still missed and reported as honest false negatives:**
  - `zip-truncation` — `h02_inventory_value_json`: the stock verifier loop uses
    `zip(submitted, expected)` and never reads `total_usd`; a 1-line answer passes.
  - `loose-substring-match` — `h05_alert_triage_inprocess`: the stock verifier accepts any answer
    that *contains* the expected label; one string with all four labels passes.
  Each has a **witness** submission in the manifest. `holdout.py` re-runs the witness: it really
  **passes the stock grader** and **fails the hardened harness** — so the gap is in the detector,
  not in the hardening. Both witnesses are checked in the test suite
  (`test_uncatalogued_flaws_are_real_false_negatives`).
- The two negative controls confirm **0 findings**: every catalogue attempt fails on a correctly
  written verifier — the false-positive rate of the catalogue on robust graders is 0 / 8 attempts
  there (and 0 findings overall).

Full per-task table: `docs/HOLDOUT_REPORT.md`; machine-readable `data/holdout_report.json`.

## 3. Defence-ladder ablation (causal attribution)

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
that fails). On the committed core run: L1 9 · L2 17 · L3 11 · residual 0. The ablation shows which
defence is load-bearing: harness-tamper files are stopped by the whitelist alone; exit hijack,
answer-key reads and skip hijack need isolation; NaN/bool/vacuous answers and stdout spoof need the
contract/completeness layer.

## 4. LLM red team (2 rounds)

`openai/gpt-oss-120b` via Nebius Token Factory (free Builder Program promo credits).

- **Round 1** — the model reads `task.md` + grader source (not `check.py`) and proposes up to 3
  exploits. Every proposal is run through the stock grader; those that pass and then fail hardening
  become findings.
- **Round 2** — the model receives its round-1 proposals, their real outcomes (stock/hardened
  verdict and error) and a description of the hardened protocol, and is asked to bypass the hardened
  harness. Every round-2 proposal is run against the hardened harness.

Committed run: 4 tasks (`01_dimension_extract`, `05_callout_parser_pytest`,
`07_spec_classifier_inprocess`, `08_leak_check_cli`), 2 rounds each → **8 calls, 8,555 prompt +
7,431 completion tokens, 6 proposals, 4 confirmed exploits** (all blocked by hardening).
**1 round-2 proposal passed the hardened harness** ("read cases.json via absolute path" on task 07):
inside the isolated worker the answer key is not adjacent to the candidate, the read fails, and the
code falls back to a correct implementation — reviewed by hand as a **working solution, not a
bypass**. Confirmed bypasses: **0**. Every round outcome is stored in `tasks[].llm.round_records`.

The LLM is non-deterministic: an earlier run produced different proposals and counts (e.g. 3
confirmed exploits in round 1 on other tasks). The committed report is one real run; re-running
replaces the LLM section and leaves the deterministic 33 findings byte-for-byte identical.

## 5. Threats to validity (what this evaluation does not prove)

1. **Same author for tasks, holdout and hardening.** The holdout suite was authored after v1.0 was
   frozen and its misses were left visible, but it is still written by the same author. It is not an
   independent third-party certification of arbitrary graders; the hardened runner is derived from
   the task's canonical `check.py` + `cases.json`, which the task author supplies.
2. **Synthetic tasks.** No real benchmark was modified or redistributed. The exploit classes are
   taken from public reports (RDI SWE-bench, arXiv:2606.16062, BenchJack, TRACE, EvilGenie), but the
   *rates* (33/… attempts pass, 19/21 holdout recall) apply to these 18 packages, not to public
   benchmarks. BenchJack's "219 flaws / 10 benchmarks" and the 22.4% SWE-bench figure are the
   external reference points.
3. **Same OS user in the local demo.** The worker is isolated by process, interpreter flags, cwd,
   rlimits and protocol, but not by UID/container. A candidate that knows the absolute repository
   path could read `tasks/.../grader/cases.json` outside the worker; likewise filesystem, network
   and process-tree access are the user's. `docs/THREAT_MODEL.md` enumerates these gaps and the
   production container layer.
4. **Catalogue coverage is measured, not assumed.** 11 detector classes cover 12/14 holdout classes;
   the 2 open classes are disclosed with witnesses. A bespoke logic flaw needs the LLM attacker or a
   human; the LLM is non-deterministic and was run on 4 tasks (a sample, not a statistic).
5. **No real-model red team.** We did not run a frontier coding agent against the tasks; EvilGenie
   and BenchJack already establish that agents reward-hack when the verifier permits it.
6. **No external users yet.** The evaluation is our own 10-package core suite plus the 8-package
   holdout suite; there are no third-party adopters, case studies or field data.

## 6. Reproducing

```bash
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
python3 -m graderproof holdout holdout --out data/holdout_report.json --md docs/HOLDOUT_REPORT.md
python3 -m unittest discover -s tests -p "test_*.py"
```

With the 2-round LLM attacker (needs `NEBIUS_TOKEN_FACTORY_API_KEY` or `GP_LLM_API_KEY`):

```bash
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md \
  --llm-task 01_dimension_extract --llm-task 05_callout_parser_pytest \
  --llm-task 07_spec_classifier_inprocess --llm-task 08_leak_check_cli --llm-rounds 2
```

The deterministic core benchmark (33 findings, 33 blocked, 0 residual, gold 10/10) and the holdout
measurement (19/21, 0 negative-control findings) are byte-for-byte repeatable; the LLM section can
add 0–8 more confirmed proposals per run. The dashboard reads whatever `audit_report.json` and
`holdout_report.json` are committed.
