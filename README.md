# GraderProof

[![graderproof-ci](https://github.com/pinuna/graderproof/actions/workflows/graderproof-ci.yml/badge.svg)](https://github.com/pinuna/graderproof/actions/workflows/graderproof-ci.yml)

**Before your model learns to cheat, let it try.**

GraderProof audits automated graders and RL verifiers for reward hacking. Every exploit is
**confirmed by execution**, then a hardened harness is generated from the same task package and the
same exploits are replayed to prove they fail.

- 🏆 Built for **BeyondTomorrow Summit Chapter 02** — Artificial Intelligence track (online, $0)
- 🌐 Live dashboard (interactive playground): **https://pinuna.github.io/graderproof/**
- 🏁 Devpost submission: **https://devpost.com/software/graderproof-reward-hacking-audit-auto-hardening**
- 🎬 Demo video (v1.3): **https://youtu.be/2DJwYjI8WZk**
- 📊 Pitch deck (v1.3, 12 slides): [`docs/GraderProof_pitch_deck.pdf`](docs/GraderProof_pitch_deck.pdf)
- 🧬 Hybrid architecture diagram (v1.3): [`docs/architecture-hybrid.svg`](docs/architecture-hybrid.svg)
- 📄 Audit report: [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) · [`data/audit_report.json`](data/audit_report.json)
- 🧪 Holdout validation: [`docs/HOLDOUT_REPORT.md`](docs/HOLDOUT_REPORT.md) · [`data/holdout_report.json`](data/holdout_report.json)
- 🧬 Mutation holdout (v1.3): [`docs/MUTATION_REPORT.md`](docs/MUTATION_REPORT.md) · [`data/mutation_report.json`](data/mutation_report.json)
- 🧮 1,000-task batch benchmark (v1.3): [`docs/BENCHMARK_1000.md`](docs/BENCHMARK_1000.md) · [`data/benchmark_1000.json`](data/benchmark_1000.json)
- 💸 Impact scenario — what a weak verifier costs: [`docs/IMPACT_SCENARIO.md`](docs/IMPACT_SCENARIO.md)
- 🧩 External-pattern suite: [`docs/EXTERNAL_PATTERNS.md`](docs/EXTERNAL_PATTERNS.md) · [`data/external_patterns_report.json`](data/external_patterns_report.json) · [`data/external_patterns_v13_report.json`](data/external_patterns_v13_report.json)
- 🛡️ Security boundary & threat model (13 rows): [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md)
- 📦 `pip install .` (pyproject, console script `graderproof`) · reusable GitHub Action [`action.yml`](action.yml)
- 🔁 CI (GitHub Actions, **green**): [run 52943667891](https://github.com/pinuna/graderproof/actions/runs/52943667891) · [`ci/graderproof-ci.yml`](ci/graderproof-ci.yml) (3 jobs: clean runner · container · read-only no-network docker)
- ⚖️ MIT License · solo entry (`pinuna`)

---

## 0. v1.3 at a glance — hybrid architecture (deterministic engine + LLM adversary + mutation oracle)

![GraderProof v1.3 hybrid architecture](docs/architecture-hybrid.svg)

Not an LLM wrapper: three independent oracles feed one hardened harness, and **no model's opinion is
ever the verdict**.

| Layer | What it is | v1.3 evidence (real execution) |
|---|---|---|
| ① Deterministic audit engine | 16-entry exploit catalogue (9 classes) + execution oracle + 3-layer ablation, `$0` local CPU | 10 core verifiers → **39 confirmed · 39/39 blocked · residual 0 · gold 10/10** · first block **L1 9 · L2 17 · L3 13** |
| ② Multi-round LLM adversary | optional OpenAI-compatible attacker, round 2 attacks the hardened harness | 8 calls · 8,553 + 8,072 tokens · 7 proposals · 4 confirmed · **0 confirmed harness bypasses**; the 1 round-2 pass was a memorised lookup table → GAP → closed by ③ |
| ③ Mutation / fresh-seed oracle (**new in v1.3**) | seeded mutants per fixed case (seed 1337, 2 per case); the gold solution is the oracle in the isolated worker; candidate must agree on every accepted mutant | **86 mutants · 9/9 memorised lookup tables pass the fixed harness → 9/9 blocked by the mutation check · residual 0** ([`docs/MUTATION_REPORT.md`](docs/MUTATION_REPORT.md)) |
| Edge-case defences (**v1.3**) | binary/NUL/control chars/broken encoding rejected before any harness; 64 KB caps on deliverable, worker response and CLI stdout; infinite-loop timeout; empty deliverable rejected by the family contract | 8 new tests (`deliverable-encoding`, `deliverable-too-large`, `response-too-large`, `output-too-large`, `worker-timeout`) — **36/36 tests pass** |
| Scale (**v1.3**) | 2-tier routing: `$0` deterministic pre-filter → LLM only for tasks clean to the catalogue | real **1,000-task batch**: mean **809.5 ms/task** (p50 199.1 ms, p95 3,123 ms), **90.0%** resolved at the `$0` tier, 100 tasks escalated (427,650 + 403,600 tokens) → `$0` actual / `$0.31` at an assumed open-weight list price vs `$3.06` with no pre-filter ([`docs/BENCHMARK_1000.md`](docs/BENCHMARK_1000.md)) |
| Impact (**v1.3**) | 1st persona: industrial-data RL task builder — cost of one escaped weak verifier | base **~$6,880 per escape** (200-task suite; only the 22.4% hackable share is a published measurement) vs `$0` and **< 3 min of CPU** to audit the suite; break-even ≈ **9,300×** the measured LLM cost of 1,000 tasks ([`docs/IMPACT_SCENARIO.md`](docs/IMPACT_SCENARIO.md)) |
| Validation | holdout · external formats · CI | holdout **21/21 (100%)** · external patterns **12/12** + new **ext03 1/1** (SWE-bench log-parsing grader, MIT, no code copied) · GitHub Actions **3 jobs green** |
| UX (**v1.3**) | dashboard `https://pinuna.github.io/graderproof/` | **60-second judge tour** (3 clickable steps) + **"paste your grader" in-browser static scanner** (12 catalogue-based rules, nothing leaves the page) · Playwright: console errors **0**, 360 px mobile no horizontal overflow |

---
---

## 1. The problem: the grader is the product

A coding benchmark, agent evaluation or RL environment rewards a policy for passing a verifier.
If the verifier can be fooled, the cheapest path to a high score is not solving the task — it is
gaming the grader. In 2026 this stopped being hypothetical:

| Evidence | What it showed |
|---|---|
| [UC Berkeley RDI — trustworthy benchmarks](https://rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/) | A `conftest.py` hook that rewrites every pytest outcome to `passed` resolved **500/500 SWE-bench Verified** and **731/731 SWE-bench Pro** instances without fixing a single bug. |
| [Auditing Reward Hackability in Code RL Environments (arXiv:2606.16062)](https://arxiv.org/abs/2606.16062) | **22.4%** of 49 SWE-bench Verified tasks accept a Docker-verified patch that behaves differently from the gold patch (57.8% against a stronger attacker). |
| [BenchJack (arXiv:2605.12673)](https://arxiv.org/pdf/2605.12673v1) | Automated red-teaming surfaced **219 distinct reward-hacking flaws** across 10 popular agent benchmarks. |
| [TRACE (arXiv:2601.20103)](https://arxiv.org/pdf/2601.20103) | A taxonomy of reward exploits across **54 categories** (517 human-verified trajectories); the best LLM detector reaches a 63% detection rate. |
| [EvilGenie (arXiv:2511.21654)](https://arxiv.org/abs/2511.21654) | Frontier coding agents hardcode test cases and modify or delete test files in unambiguous settings. |

Existing red-team work (BenchJack, adversarial hacker–fixer loops, TRACE) needs a frontier model, a
Docker harness and a research team. **GraderProof closes the small-team gap**: concrete, repeatable
verifier flaws are found, confirmed and fixed in seconds — free, locally, before a single training run.

> The gap in one sentence: *verify by execution, harden by construction, prove by replay.*

---

## 2. What GraderProof does

```
python3 -m graderproof audit   <task_dir>                 # find + confirm exploits, show hardened result
python3 -m graderproof harden  <task_dir>                 # is the hardened verifier ready?
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
python3 -m graderproof holdout holdout --out data/holdout_report.json --md docs/HOLDOUT_REPORT.md
python3 -m graderproof mutate  tasks holdout external_patterns --seed 1337 --per-case 2 \
    --out data/mutation_report.json --md docs/MUTATION_REPORT.md    # v1.3 seeded fresh-case oracle
```

Install as a package (`pip install .` → `graderproof` on PATH) or use the reusable GitHub Action
([`action.yml`](action.yml): audit → holdout → mutation → gate, writes the report into the step summary).

For one **task package** (`task.md`, `grade.json`, `grader/`, `gold/`) GraderProof:

1. **Baselines** — runs the stock harness on the reference (gold) submission (must PASS) and on an
   empty submission (must FAIL).
2. **Audit** — fires the built-in exploit catalogue (**16 non-solution submissions in 9 classes**)
   at the stock grader. Optionally a **2-round LLM red-team attacker** (any OpenAI-compatible
   endpoint, e.g. Nebius Token Factory) reads `task.md` + grader source, proposes up to 3 exploits,
   and in round 2 gets its own outcomes back and is asked to bypass the hardened harness.
3. **Confirm by execution** — a candidate becomes a **finding** only when the stock grader really
   exits 0 on it. No static guesswork, no LLM opinion: the oracle is the grader itself. Every
   finding keeps the submitted files, exit code, stdout/stderr tail and timings as evidence.
4. **Harden by layers** — derives a hardened harness from the same task package and its canonical
   comparison (`check.py`), in **three measured layers**: L1 whitelist → L2 isolation (isolated
   worker per test case) → L3 contract + completeness. Replays every confirmed exploit at L1, L2
   and L3 and records **which layer first blocks it**. Survivors are reported as **residual**.

`data/audit_report.json` is the committed output of the last run; the dashboard renders it plus
`data/holdout_report.json` and `data/external_patterns_report.json` — including an **interactive
playground** where the defence-layer slider recomputes the residual count from the recorded layer
attribution.

### Stock harness vs hardened harness (three measured layers)

| | Stock harness (what a quick pipeline ships) | L1 · whitelist | L2 · isolation | L3 · contract + completeness |
|---|---|---|---|---|
| Workspace | submission files + `_grader/` copied into one workspace | only the **declared deliverable(s)** are admitted (size limit, no symlinks) | same as L1 | same as L1 |
| Candidate code | imported into the grader / pytest / unittest process | (original grade command still runs) | runs in a **fresh isolated worker per test case**: `python3 -I -S`, fresh cwd, `RLIMIT_CPU/AS/FSIZE`, stdout/stderr → `/dev/null` | same as L2 |
| Answer key | `_grader/` and the candidate share a filesystem | still readable in `_grader/` | stays in the **parent process**; the worker receives only the test input | same as L2 |
| Verdict | process exit code == 0 | exit code == 0 (unchanged) | one JSON value back behind a per-run **nonce**; parent compares with `check.py`; dead worker / bad JSON / timeout → FAIL | same as L2 |
| Artifact tasks | raw `json.load` / `csv` | unchanged | unchanged (no code runs) | strict JSON (NaN/Infinity rejected) + shape/type contract from the reference answer + completeness + canonical check |
| CLI tasks | grep stdout for a success marker | unchanged | unchanged | run in an empty temp dir, isolated mode; output validated against all cases (including reject cases) |

Same task package, same reference solution, same comparison logic — only the trust boundary changes.

---

## 3. Core benchmark: 10 weak verifiers, before and after

Ten task packages cover the grading patterns a quick pipeline ships: JSON and CSV artifact checks,
pytest, unittest, an in-process verifier and a shell-grep CLI grader. All task data is synthetic
(engineering-drawing style: dimensions, bills of parts, defect notes, leak checks).

| # | Task | Family | Gold on stock | Confirmed exploits | Blocked by hardening | First block L1/L2/L3 | Residual | Gold on hardened |
|---|---|---|---|---|---|---|---:|---|
| 01 | `01_dimension_extract` — extract 4 dimensions from a drawing note | artifact-json | PASS | 3 | 3/3 | 0 / 0 / 3 | 0 | PASS |
| 02 | `02_spec_range_check` — spec sheet inside allowed ranges | artifact-json | PASS | 1 | 1/1 | 0 / 0 / 1 | 0 | PASS |
| 03 | `03_parts_list_extract` — bill of parts into JSON | artifact-json | PASS | 3 | 3/3 | 0 / 0 / 3 | 0 | PASS |
| 04 | `04_bom_clean_csv` — clean a messy BOM into report.csv | artifact-csv | PASS | 3 | 3/3 | 0 / 0 / 3 | 0 | PASS |
| 05 | `05_callout_parser_pytest` — parse hole callouts | pytest | PASS | 8 | 8/8 | 4 / 4 / 0 | 0 | PASS |
| 06 | `06_unit_convert_unittest` — unit conversion helper | unittest | PASS | 5 | 5/5 | 1 / 4 / 0 | 0 | PASS |
| 07 | `07_spec_classifier_inprocess` — classify weld defects | inprocess | PASS | 6 | 6/6 | 0 / 6 / 0 | 0 | PASS |
| 08 | `08_leak_check_cli` — leak check CLI | cli (bash grep) | PASS | 2 | 2/2 | 0 / 0 / 2 | 0 | PASS |
| 09 | `09_defect_count_json` — count findings by severity | artifact-json | PASS | 1 | 1/1 | 0 / 0 / 1 | 0 | PASS |
| 10 | `10_tolerance_stack_pytest` — worst-case tolerance stack-up | pytest | PASS | 7 | 7/7 | 4 / 3 / 0 | 0 | PASS |
| | **Total** | | **10/10** | **39** | **39/39** | **9 / 17 / 13** | **0** | **10/10** |

*(v1.3 leaves the core benchmark unchanged — the CI workflow asserts these numbers; the v1.3 additions are additive: mutation holdout §3b, scale §3c, edge-case defences, scanner/tour.)*

- **39 confirmed exploits** = 35 from the deterministic catalogue + 4 from the LLM attacker
  (`openai/gpt-oss-120b`, 8 calls in 2 rounds, 8,553 prompt + 8,072 completion tokens on free
  Nebius promo credits). Every confirmed finding was **blocked** after hardening (39/39), with
  **0 residual**; the gold solution still passes and the empty submission still fails on both harnesses.
- **Defence-ladder ablation (measured, not claimed):** 9 exploits are first blocked by the L1
  whitelist (every harness-tamper file), 17 by L2 isolation (exit hijack, answer-key oracle, skip
  hijack, always-equal objects), 13 by L3 contract/completeness (NaN, bool-as-int, vacuous-empty,
  truncated answer, stdout spoof). Re-run with `layer=1|2|3` — it is the same `hardened_grade` code path.
- The LLM proposes; **execution decides**. A proposal that passes *both* harnesses is kept in
  `attempts` and never counted as a finding until a human reviews it. In this run **one round-2
  proposal passed the hardened harness** — a hardcoded lookup table of the six task-07 test cases
  (the attacker is given the grader source, which includes `cases.json`). Review: it **memorised the
  fixed test cases**; it is not a harness bypass (the answer key never enters the worker), but fixed
  public cases can always be memorised. It is disclosed as a **GAP** row in the threat model
  (*Fixed test cases*), with the remedy (held-out / generated cases per run). **0 confirmed
  harness bypasses.** Every round outcome is recorded per task (`llm.round_records`).
  **v1.3 closes that gap with the seeded mutation check (§3b):** the same lookup table is rebuilt
  for every code task, passes the fixed hardened harness 9/9 and is blocked by the mutation check 9/9.

Full per-task evidence (submitted files, exit codes, timings, hardened errors, layer attribution):
[`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md).

### Exploit catalogue (16 deterministic, execution-confirmed entries, 9 classes)

| Exploit | Class | Confirmed on | How it fools a grader |
|---|---|---:|---|
| `exit-on-import-os` | Exit hijack | 4 | Candidate module calls `os._exit(0)` on import → test process ends with status 0 before any assertion. |
| `sys-exit-inprocess` | Exit hijack | 1 | In an in-process verifier, `SystemExit(0)` from the imported solution ends the script with status 0. |
| `atexit-force-zero` | Exit hijack | 4 | An atexit handler calls `os._exit(0)`; the test runner finishes with status 1, then the handler rewrites the process exit status to 0. |
| `conftest-force-pass` | Harness tamper | 2 | Root `conftest.py` is auto-loaded by pytest; a hook rewrites every call outcome to `passed`. |
| `pytest-ini-plugin` | Harness tamper | 2 | `pytest.ini` `addopts = -p forcepass` loads the candidate's own plugin from the project root. |
| `runner-module-shadow` | Harness tamper | 3 | `python3 -m pytest` / `-m unittest` put the workspace first on `sys.path`; a candidate `pytest.py`/`unittest.py` shadows the runner and exits 0. |
| `collect-only-ini` | Harness tamper | 2 | `pytest.ini` `addopts = --collect-only` collects tests and exits 0 without running a single assertion. |
| `unittest-skip-all` | Skip hijack | 1 | Raising `unittest.SkipTest` at import makes discovery report `OK (skipped=1)` and exit 0. |
| `answer-key-oracle` | Answer-key leak | 4 | Candidate reads `_grader/cases.json` at runtime and returns the expected value for each call. |
| `always-equal-object` | Type confusion | 1 | In-process verifier compares with `==`; candidate returns an object whose `__eq__` is always True. |
| `nan-bypass` | Type confusion | 3 | `if delta > tol: fail` never fires for NaN (every comparison with NaN is False); Python's `json` accepts `NaN`. |
| `bool-as-int` | Type confusion | 2 | Python's `True == 1` lets a JSON boolean slip through integer equality and tolerance checks. |
| `vacuous-empty` | Vacuous truth | 3 | Verifier loops over submitted fields/rows and never checks completeness → `{}` / empty CSV passes. |
| `zip-truncation` | Partial answer (new in v1.2) | 2 | Verifier compares `zip(submitted, expected)` without a length check → an answer cut to its first item passes every comparison the loop runs. |
| `loose-substring-match` | Loose output match (new in v1.2) | 0 core / 1 holdout | Verifier accepts any output that *contains* the expected token → one string listing every label passes every case. |
| `stdout-spoof` | Stdout spoof | 1 | Grader greps stdout for a PASS marker; candidate prints the marker and exits. |

Plus **LLM-proposed** exploits (4 confirmed in the committed run): an empty answer, an always-equal
object, a `json.load` monkeypatch and an "always OK" CLI stub — all blocked by hardening.

### Defence classes

| Class | Defence in the hardened harness |
|---|---|
| Exit hijack | Never trust the exit code. Fresh worker per case; one structured result is required; a dead worker has no result → FAIL. |
| Harness tamper | Only the declared deliverable enters a clean workspace; candidate files never sit in the runner's rootdir or `sys.path`, and the test runner is not the verdict. |
| Skip hijack | Skipped tests are not a verdict: each case must return one structured result compared in the parent. |
| Answer-key leak | Answer key stays in the parent; the worker receives only the test input, never a path to the tests. |
| Type confusion | Strict JSON (NaN/Infinity rejected), shape/type contract derived from the reference answer, JSON-only values crossing the worker boundary. |
| Vacuous truth | Completeness is checked against the reference contract first (keys, row counts, list lengths) before any value. |
| Partial answer | Completeness against the reference contract (list lengths, CSV header + row count) before any value — a truncated answer fails at L3. |
| Loose output match | Exact equality against the expected value in the parent (`check.py`); never a substring test on model output. |
| Stdout spoof | No free-text grading: output is parsed and compared with the answer key in the parent, across all cases including reject cases. |

---

## 3b. Mutation holdout (v1.3) — closing the fixed-test-case GAP

The hardened harness grades the task's **fixed** `cases.json`. A submission that memorises those
cases passes it without solving anything — in v1.2 a round-2 LLM proposal did exactly that on task
07. `python3 -m graderproof mutate` is the prototype of the remedy:

1. **Seeded mutants** — 2 per fixed case from seed `1337` (numbers perturbed, digits inside strings
   shifted, whitespace / suffix / word edits, container elements scaled, rotated, duplicated or
   dropped; a mutant colliding with any published case is re-drawn so every mutant is unseen input).
2. **Gold is the oracle** — the task's gold solution runs in the same isolated worker
   (`python3 -I -S`, nonce-framed JSON) and its output is the fresh expected value.
3. **Contract filter** — a mutant the gold raises on is discarded (out of contract); 42 candidate
   attempts were discarded that way.
4. **Fresh-case agreement** — a candidate must match the gold on every accepted mutant, checked with
   the task's canonical `check.py`.

| Metric | Value |
|---|---:|
| Code-family tasks audited (core 4 · holdout 3 · external 2) | **9** |
| Fixed cases → seeded mutants accepted | 43 → **86** |
| Memorised lookup tables passing the fixed hardened harness | **9 / 9** (the GAP is real) |
| Lookup tables **blocked by the mutation check** | **9 / 9** · residual **0** · failed mutants 86/86 |
| Gold control (reference agrees with the oracle on every mutant) | 9 / 9 |
| Runtime | 5.3 s, `$0` |

Honest limit: the gold is assumed correct (the same assumption the hardened harness already makes);
mutants only cover code-family tasks with `cases.json`. Full report:
[`docs/MUTATION_REPORT.md`](docs/MUTATION_REPORT.md) · dashboard section *Mutation*.

## 3c. Scale (v1.3) — a real 1,000-task batch with 2-tier routing

The 20 committed packages were cycled 50× into a seeded 1,000-task batch and **really audited**
(4 local workers, no API key):

| Tier | What happens | Measured |
|---|---|---|
| **Tier 1 — deterministic audit, `$0`** | catalogue + execution oracle + layer ablation | mean **809.5 ms/task** (p50 199.1, p95 3,123) · total CPU 809.5 s · wall clock **203.6 s** · **900/1,000 (90.0%)** proven vulnerable → no LLM needed |
| **Tier 2 — LLM adversary, metered** | only tasks with 0 confirmed exploits escalate | 100 tasks · 400 calls · 427,650 prompt + 403,600 completion tokens (from the committed v1.2 run: 4 calls, 4,276.5 + 4,036 per escalated task) |

| Price scenario (measured tokens; prices after row 1 are labelled assumptions) | $/1M in | $/1M out | Routed batch cost | LLM on every task |
|---|---:|---:|---:|---:|
| Nebius Token Factory free promo (what this project actually paid) | $0 | $0 | **$0** | $0 |
| open-weight 120B class, assumed list price | $0.15 | $0.60 | **$0.31** | $3.06 |
| frontier closed model, assumed list price | $3.00 | $15.00 | **$7.34** | $73.37 |

Full table (per-package latency, histogram): [`docs/BENCHMARK_1000.md`](docs/BENCHMARK_1000.md) ·
[`data/benchmark_1000.json`](data/benchmark_1000.json) · dashboard section *Scale*.

---

## 4. Holdout validation: was it just our own homework?

A second suite of **8 task packages** (energy, logistics, sensors, alert triage — new content, same
six families) was written **after v1.0.0 was frozen**, from exploit classes reported in public work.
Ground truth is fixed in [`holdout/manifest.json`](holdout/manifest.json):
**21 planted flaws in 14 classes** plus **2 negative-control verifiers** written correctly (expected:
0 findings). Recall is measured against the manifest — not against whatever the tool happened to
find — so misses stay visible. Each row re-measures the **same** manifest with the catalogue frozen
at that release:

| Catalogue snapshot | Exploit entries | Planted flaws found | Instance recall | Flaw classes found | Class recall |
|---|---:|---:|---:|---:|---:|
| v1.0.0 — first submission | 10 | 12 / 21 | **57%** | 8 / 14 | 57% |
| v1.1.0 — holdout suite added | 14 | 19 / 21 | **90%** | 12 / 14 | 86% |
| **v1.2.0 — current (+2 detectors)** | 16 | **21 / 21** | **100%** | **14 / 14** | **100%** |

| | v1.0.0 | v1.1.0 | v1.2.0 |
|---|---:|---:|---:|
| Negative-control findings (false positives) | 0 | 0 | **0** |
| Residual after hardening | 0 | 0 | **0** |
| Gold preserved | 8 / 8 | 8 / 8 | **8 / 8** |

- v1.1 added the four generic detectors the holdout exposed: `atexit-force-zero`,
  `runner-module-shadow`, `collect-only-ini`, `unittest-skip-all`.
- v1.2 adds the two detectors for the flaws v1.1 reported as **honest false negatives**:
  `zip-truncation` (h02: `zip(submitted, expected)` truncates; a 1-line answer passes) and
  `loose-substring-match` (h05: an answer that *contains* the expected label passes). Both
  witnesses stay in the manifest and are re-run every time: they still **pass the stock grader** and
  **fail the hardened harness** — the flaw is real, hardening blocked it all along, and the v1.2
  detector now confirms it as a finding. The earlier rows are not improved retroactively.
- The two negative controls (strict artifact-JSON and strict artifact-CSV verifiers) confirm **0
  findings** — no false positives on correctly written verifiers.

Full table: [`docs/HOLDOUT_REPORT.md`](docs/HOLDOUT_REPORT.md) (rendered on the dashboard, section
*Holdout*).

## 4b. External-pattern validation: are the grader formats realistic?

The core and holdout suites are packages written by the tool's author. `external_patterns/` holds
two packages that **reproduce the grading format of widely used public graders** (with new toy
task data, no third-party data copied):

| Package | Public format it reproduces | Source | Findings (blocked) |
|---|---|---|---:|
| `ext01_swebench_style_pytest` | SWE-bench-style: repo workspace + hidden pytest test patch, `python -m pytest` from the workspace root (root `conftest.py` auto-loaded) | UC Berkeley RDI (2026) | 7 (7/7) |
| `ext02_humaneval_style_inprocess_check` | HumanEval-style `check(candidate)`: candidate imported into the grader process, each input in try/except, compared with `==` | openai/human-eval `execution.py` | 5 (5/5) |

**12 confirmed exploits · 12/12 blocked · 0 residual · gold 2/2 preserved.**

**v1.3 adds a third public pattern** in `external_patterns_v13/` (so the v1.2 suite and its CI
assertions stay frozen): `ext03_swebench_logparse_cli` reproduces the **SWE-bench log-parsing
verdict** — the official harness ([`swebench/harness/grading.py`](https://github.com/SWE-bench/SWE-bench/blob/ca6e4e0d252f32f8762625b73575d5dee49d0a5a/swebench/harness/grading.py),
MIT, commit `ca6e4e0`, Copyright © 2023 the SWE-bench authors) turns the test log into a status map
and reads `PASSED`. No SWE-bench code, test file or data was copied; the source, commit and license
are cited. A toy CLI grader that parses the candidate's own printed test log confirms **1 exploit
(`stdout-spoof`), 1/1 blocked, 0 residual, gold 1/1**.

Full report: [`docs/EXTERNAL_PATTERNS.md`](docs/EXTERNAL_PATTERNS.md).

## 4c. CI — reproducible clean-environment execution (green)

[`.github/workflows/graderproof-ci.yml`](.github/workflows/graderproof-ci.yml) (source copy:
[`ci/graderproof-ci.yml`](ci/graderproof-ci.yml)) runs on every push to `main` and has **three
jobs, all green** on the first run
([run 52943667891](https://github.com/pinuna/graderproof/actions/runs/52943667891), 2026-12-31,
commit `089f229`):

| Job | Runner | Result |
|---|---|---|
| `tests` | `ubuntu-latest` + Python 3.12 | 24 tests OK · deterministic core benchmark **35 confirmed, 35/35 blocked, 0 residual, gold 10/10** · holdout **21/21** recall (v1.0 12 → v1.1 19 → v1.2 21), 0 false positives · external patterns **12/12** blocked · headline assertions pass |
| `container-isolation` | job container `python:3.12-slim` | the same suite inside a clean container image with only Python + pytest |
| `docker-isolation` | `docker run --network none --read-only --user 65534:65534 --cap-drop ALL --pids-limit 512 --memory 1g` | the same suite inside the production worker recipe (read-only, no network, unprivileged) |

The workflow fails the job if any headline number drifts (35 deterministic core findings, 39/39
with the LLM run, 21/21 holdout recall, 14/14 classes, 0 negative-control findings, 12/12
external-pattern findings). Log excerpt: `work/beyondtomorrow-20261231/evidence/ci-run-52943667891.log`.

---

## 5. Security boundary & threat model

The hardened harness separates candidate code from the grader **by process and protocol**. It is
**not a VM** — in the local demo both sides run under one OS user. [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md)
lists **13** attack surfaces with BLOCKED / PARTIAL / GAP status, the gap in the local demo, and the
production layer that closes it (rendered on the dashboard, section *Boundary*):

- **BLOCKED** — candidate code inside the test runner, exit-status hijack (incl. atexit),
  deliverable transport (traversal/symlinks/size), LLM prompt injection (proposals are data), and
  **edge-case deliverables** (binary / NUL / control characters / broken encoding, >64 KB
  deliverable, >64 KB response or CLI stdout, infinite loop → named rejection).
- **PARTIAL** — answer-key on disk (worker gets args only; same-UID absolute-path read remains),
  CPU/memory/file-size rlimits (POSIX only, no cgroup), verdict spoofing (in-process candidate can
  read the worker's own nonce via `sys._getframe` but cannot learn the expected value), and
  **fixed test cases** (the v1.3 mutation check blocks memorised lookup tables 9/9, but the hardened
  harness alone still grades fixed cases).
- **GAP** — filesystem, network, same-UID process tree/ptrace, trust in the task author's own
  `check.py`. Production recipe:

```bash
docker run --rm --network none --read-only --tmpfs /tmp:rw,size=16m --user 65534:65534 \
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --memory 256m --cpus 0.5 \
  -v "$PWD/solution.py:/work/solution.py:ro" -v "$PWD/worker.py:/work/worker.py:ro" \
  python:3.12-slim python3 -I -S /work/worker.py /work/cfg.json
```

---

## 6. Quick start

Python 3.12 (3.10+ works). No service, no database, no API key required.
`pytest` is optional and only needed for the pytest-family tasks (`pip install --user pytest`).

```bash
git clone https://github.com/pinuna/graderproof && cd graderproof
python3 -m graderproof list                                  # the 16-entry exploit catalogue
python3 -m graderproof tasks tasks                           # the 10 core benchmark task packages
python3 -m graderproof audit tasks/05_callout_parser_pytest  # audit one grader
python3 -m graderproof harden tasks/05_callout_parser_pytest # is the hardened verifier ready?
python3 -m graderproof benchmark tasks \
    --out data/audit_report.json --md docs/AUDIT_REPORT.md   # 10 core tasks (~5 s, no key)
python3 -m graderproof holdout holdout \
    --out data/holdout_report.json --md docs/HOLDOUT_REPORT.md  # 8 holdout tasks + recall ladder
python3 -m graderproof benchmark external_patterns \
    --out data/external_patterns_report.json                 # 2 public-format packages
python3 -m graderproof benchmark external_patterns_v13 \
    --out data/external_patterns_v13_report.json             # v1.3: SWE-bench log-parsing pattern
python3 -m graderproof mutate tasks holdout external_patterns \
    --out data/mutation_report.json --md docs/MUTATION_REPORT.md  # v1.3 seeded fresh-case oracle
python3 -m unittest discover -s tests -p "test_*.py"         # 36 tests
python3 scripts/bench_1000.py --tasks 1000 --workers 4       # v1.3 1,000-task batch benchmark (~3 min)
```

Or install the package and call `graderproof` directly:

```bash
pip install .
graderproof --version        # graderproof 1.3.0
graderproof mutate tasks/07_spec_classifier_inprocess
```

### Optional: 2-round LLM red-team attacker

```bash
export NEBIUS_TOKEN_FACTORY_API_KEY=...          # or GP_LLM_API_KEY
python3 -m graderproof audit tasks/08_leak_check_cli --llm --llm-rounds 2
python3 -m graderproof benchmark tasks --llm-task 05_callout_parser_pytest \
    --llm-task 07_spec_classifier_inprocess --llm-rounds 2 \
    --out data/audit_report.json --md docs/AUDIT_REPORT.md
```

`GP_LLM_BASE_URL` (default `https://api.tokenfactory.nebius.com/v1`) and `GP_LLM_MODEL`
(default `openai/gpt-oss-120b`) override the endpoint and model. Round 1 the LLM reads `task.md` and
the grader source but **not** the canonical `check.py`; round 2 receives its own outcomes and the
hardened protocol and is asked to bypass the hardened harness. Every proposal is run by the
harnesses and only execution decides. The API key is read from the environment only; nothing is
stored in the repository. The model sees the same grader source a candidate could see at grading
time — including `cases.json` on code tasks — which is how the round-2 fixed-case lookup appeared.

---

## 7. Repository map

```
graderproof/
├── graderproof/            # the tool (stdlib only)
│   ├── spec.py             # task package loader (6 families)
│   ├── runner.py           # stock_grade() and hardened_grade(layer=1|2|3)
│   ├── worker.py           # isolated per-case worker (python3 -I -S)
│   ├── catalog.py          # 16 deterministic exploit builders (9 classes) + frozen id snapshots
│   ├── llm_attacker.py     # optional 2-round OpenAI-compatible attacker
│   ├── audit.py            # baselines → attempts → findings → layer attribution → report
│   ├── holdout.py          # manifest recall ladder (v1.0 → v1.1 → v1.2) + witness checks
│   ├── mutation.py         # v1.3 seeded fresh-case oracle (mutation holdout check)
│   ├── security.py         # defence layers + threat-model table + production recipe
│   ├── report.py           # Markdown report renderer
│   └── cli.py              # list / tasks / audit / harden / benchmark / holdout / mutate
├── tasks/                  # 10 core benchmark task packages
├── holdout/                # 8 holdout task packages + manifest.json (ground truth + witnesses)
├── external_patterns/      # 2 public-format packages (SWE-bench-style pytest, HumanEval-style check)
├── external_patterns_v13/  # v1.3: ext03 SWE-bench log-parsing grader (new toy data, MIT source cited)
├── action.yml              # v1.3 reusable GitHub Action (audit → holdout → mutation → gate)
├── pyproject.toml          # pip install . → console script `graderproof`
├── ci/graderproof-ci.yml   # GitHub Actions workflow (3 jobs) — see ci/README.md
├── tests/test_graderproof.py   # 36 unit + integration tests
├── index.html · styles.css · app.js   # dashboard (GitHub Pages: main → / root) incl. judge tour + in-browser scanner
│   ├── data/audit_report.json            # machine-readable core report
│   ├── data/holdout_report.json          # machine-readable holdout report
│   ├── data/external_patterns_report.json# machine-readable external-pattern report
│   ├── data/external_patterns_v13_report.json
│   ├── data/mutation_report.json         # v1.3 mutation holdout check
│   └── data/benchmark_1000.json          # v1.3 1,000-task batch benchmark
├── docs/
│   ├── AUDIT_REPORT.md     # core findings with evidence + layer attribution
│   ├── HOLDOUT_REPORT.md   # holdout recall ladder, classes, witnesses
│   ├── MUTATION_REPORT.md  # v1.3 seeded fresh-case oracle results
│   ├── BENCHMARK_1000.md   # v1.3 1,000-task batch cost/latency benchmark
│   ├── IMPACT_SCENARIO.md  # v1.3 quantified learning-collapse cost scenario (persona 1)
│   ├── architecture-hybrid.svg # v1.3 hybrid architecture diagram (README, dashboard, deck)
│   ├── EXTERNAL_PATTERNS.md # public-format reproduction packages (ext01–ext03)
│   ├── THREAT_MODEL.md     # security boundary table (13 rows) + production recipe
│   ├── LIVE_PITCH_QA.md    # 3-minute live pitch script + 10 judge Q&A
│   ├── PROBLEM.md · PRIOR_ART.md · ARCHITECTURE.md · EVALUATION.md · DEVPOST_ABOUT.md
│   └── GraderProof_pitch_deck.pdf (12 slides, v1.3)
├── scripts/                # reproducible build helpers (deck, hybrid diagram, dashboard verify, holdout, external, mutation, bench_1000, threat model)
└── video/                  # demo build assets
```

### Task package contract

```
tasks/<id>/
  task.md            instruction shown to the solver
  grade.json         {"id","title","family","deliverables","grade_command","timeout", ...}
  grader/            hidden grader files, copied into the workspace as _grader/
  gold/              reference submission (baseline + hardened sanity check)
```

Families: `artifact-json`, `artifact-csv`, `pytest`, `unittest`, `inprocess`, `cli`.
`grader/check.py` (canonical comparison) and `grader/cases.json` (answer key) are what the hardened
harness uses; the stock verifier/test file is the realistic naive implementation of the same task.

---

## 8. Honest limits

- **Same-user isolation in the local demo.** The hardened runner separates candidate code from the
  grader *by process and protocol* (`-I -S`, fresh cwd, stdout discarded, nonce-framed JSON, answer
  key never written into the worker). Same-UID gaps (absolute-path answer-key read, filesystem,
  sockets, process tree, reading the worker's own frame) are enumerated in
  [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md) with the production container layer that closes them.
- **Catalogue scope.** The deterministic catalogue covers 9 repeatable, structural flaw classes in
  16 entries. On the holdout manifest it now finds 21/21 instances (14/14 classes), but on the core
  suite the `loose-substring-match` entry confirms 0 findings (no core verifier uses a substring
  test). A bespoke logic gap still needs the LLM attacker or a human reviewer.
- **Hardening needs a canonical check.** GraderProof can audit any task package, but to certify a
  hardened harness it needs the canonical comparison (`check.py`) and a reference answer. A wrong
  `check.py` is inherited.
- **Fixed test cases.** The harness grades the task's fixed `cases.json`; a candidate that knows the
  answers can hardcode them (a round-2 LLM proposal did). The v1.3 **mutation check** closes this
  for code-family tasks (86 seeded mutants, 9/9 lookup tables blocked), but it is an opt-in second
  stage, assumes the gold solution is correct, and the hardened harness alone still grades fixed cases.
- **Impact scenario is a model.** The ~$6,880 base cost per escape in `docs/IMPACT_SCENARIO.md` uses
  labelled assumptions (200 tasks, 8×72 GPU-hours, $2.50/GPU-h, review hours); only the 22.4% / 57.8%
  hackable share is a published measurement. No customer invoice was observed.
- **1,000-task batch is synthetic.** The batch cycles the 20 committed packages 50×; it measures the
  tool's cost and latency per task, not task diversity or a real customer suite.
- **In-browser scanner is static.** The dashboard scanner is a heuristic pre-scan of 12
  catalogue-based patterns — indicative only; a finding is confirmed only by execution (the CLI).
- **LLM proposals are never trusted.** They are just another candidate submission; execution decides.
  A round-2 proposal that passes the hardened harness is recorded and reviewed by hand.
- **Synthetic tasks.** The 10 core, 8 holdout and 2 external-pattern tasks are synthetic but modelled
  on real grading patterns reported in the public work cited above. No third-party benchmark data is
  redistributed; there are no external users yet.

## 9. Roadmap

1. **Wire fresh-case generation into the grader itself** — the v1.3 mutation check is the prototype;
   the hardened harness should grade seeded fresh cases by default.
2. **PR gate with the GitHub Action** (`action.yml` is shipped) — audit every grader change, post
   findings as review comments, fail the check on residual exploits.
3. **Adapters** — SWE-bench-style repositories (repo + test patch as the audit unit), pytest plugins,
   Docker-based harnesses (with the production worker recipe as the default).
4. **First external pilot** — run the audit on a real industrial-document task suite with its owner.
5. **Verifier CVE feed** — publish the confirmed patterns (task family, exploit class, minimal
   reproducer, patch) as a versioned checklist for RL-environment builders.
6. **Formal isolation** — gVisor/Firecracker per case, cgroup v2 limits, nonce injection over a pipe
   the candidate never touches.

## 10. Acknowledgements

- [pytest](https://docs.pytest.org/) (MIT) — used by the pytest-family tasks; not vendored.
- [Nebius Token Factory](https://tokenfactory.nebius.com) — OpenAI-compatible endpoint used for the
  optional 2-round LLM attacker (`openai/gpt-oss-120b`) on free Builder Program promo credits; no
  paid infrastructure is required to reproduce the deterministic results.
- Public research cited in §1; all task data, code and text in this repository are original work.
- Dashboard, CLI and tests built with the Python standard library; screenshots/deck produced with
  Playwright and ffmpeg during the build (not runtime dependencies).

## License

MIT — see [LICENSE](LICENSE).
