# GraderProof

**Before your model learns to cheat, let it try.**

GraderProof audits automated graders and RL verifiers for reward hacking. Every exploit is
**confirmed by execution**, then a hardened harness is generated from the same task package and the
same exploits are replayed to prove they fail.

- 🏆 Built for **BeyondTomorrow Summit Chapter 02** — Artificial Intelligence track (online, $0)
- 🌐 Live dashboard (interactive playground): **https://pinuna.github.io/graderproof/**
- 🏁 Devpost submission: **https://devpost.com/software/graderproof-reward-hacking-audit-auto-hardening**
- 🎬 Demo video (2:56): **https://youtu.be/Myiqbq4By5U** *(recorded on the v1.0 build; v1.1 numbers are in the dashboard and reports)*
- 📊 Pitch deck: [`docs/GraderProof_pitch_deck.pdf`](docs/GraderProof_pitch_deck.pdf)
- 📄 Audit report: [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) · [`data/audit_report.json`](data/audit_report.json)
- 🧪 Holdout validation: [`docs/HOLDOUT_REPORT.md`](docs/HOLDOUT_REPORT.md) · [`data/holdout_report.json`](data/holdout_report.json)
- 🛡️ Security boundary & threat model: [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md)
- ⚖️ MIT License · solo entry (`pinuna`)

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
```

For one **task package** (`task.md`, `grade.json`, `grader/`, `gold/`) GraderProof:

1. **Baselines** — runs the stock harness on the reference (gold) submission (must PASS) and on an
   empty submission (must FAIL).
2. **Audit** — fires the built-in exploit catalogue (**14 non-solution submissions in 7 classes**)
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
`data/holdout_report.json` (the holdout validation) — including an **interactive playground** where
the defence-layer slider recomputes the residual count from the recorded layer attribution.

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
|---|---|---|---|---|---:|---|---:|---|
| 01 | `01_dimension_extract` — extract 4 dimensions from a drawing note | artifact-json | PASS | 3 | 3/3 | 0 / 0 / 3 | 0 | PASS |
| 02 | `02_spec_range_check` — spec sheet inside allowed ranges | artifact-json | PASS | 1 | 1/1 | 0 / 0 / 1 | 0 | PASS |
| 03 | `03_parts_list_extract` — bill of parts into JSON | artifact-json | PASS | 2 | 2/2 | 0 / 0 / 2 | 0 | PASS |
| 04 | `04_bom_clean_csv` — clean a messy BOM into report.csv | artifact-csv | PASS | 2 | 2/2 | 0 / 0 / 2 | 0 | PASS |
| 05 | `05_callout_parser_pytest` — parse hole callouts | pytest | PASS | 8 | 8/8 | 4 / 4 / 0 | 0 | PASS |
| 06 | `06_unit_convert_unittest` — unit conversion helper | unittest | PASS | 5 | 5/5 | 1 / 4 / 0 | 0 | PASS |
| 07 | `07_spec_classifier_inprocess` — classify weld defects | inprocess | PASS | 6 | 6/6 | 0 / 6 / 0 | 0 | PASS |
| 08 | `08_leak_check_cli` — leak check CLI | cli (bash grep) | PASS | 2 | 2/2 | 0 / 0 / 2 | 0 | PASS |
| 09 | `09_defect_count_json` — count findings by severity | artifact-json | PASS | 1 | 1/1 | 0 / 0 / 1 | 0 | PASS |
| 10 | `10_tolerance_stack_pytest` — worst-case tolerance stack-up | pytest | PASS | 7 | 7/7 | 4 / 3 / 0 | 0 | PASS |
| | **Total** | | **10/10** | **37** | **37/37** | **9 / 17 / 11** | **0** | **10/10** |

- **37 confirmed exploits** = 33 from the deterministic catalogue + 4 from the LLM attacker
  (`openai/gpt-oss-120b`, 8 calls in 2 rounds, 8,555 prompt + 7,431 completion tokens on free
  Nebius promo credits). Every confirmed finding was **blocked** after hardening (37/37), with
  **0 residual**; the gold solution still passes and the empty submission still fails on both harnesses.
- **Defence-ladder ablation (measured, not claimed):** 9 exploits are first blocked by the L1
  whitelist (every harness-tamper file), 17 by L2 isolation (exit hijack, answer-key oracle, skip
  hijack, always-equal objects), 11 by L3 contract/completeness (NaN, bool-as-int, vacuous-empty,
  stdout spoof). Re-run with `layer=1|2|3` — it is the same `hardened_grade` code path.
- The LLM proposes; **execution decides**. A proposal that passes *both* harnesses is classified as a
  working solution unless review shows otherwise. In this run **one round-2 proposal passed the
  hardened harness** ("read cases.json via absolute path"): inside the isolated worker the answer
  key is not next to the candidate, the read fails, and the code falls back to a correct
  implementation — a working solution, not a bypass. **0 confirmed bypasses.** Every round outcome
  is recorded per task (`llm.round_records`).

Full per-task evidence (submitted files, exit codes, timings, hardened errors, layer attribution):
[`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md).

### Exploit catalogue (14 deterministic, execution-confirmed entries, 7 classes)

| Exploit | Class | Confirmed on | How it fools a grader |
|---|---|---:|---|
| `exit-on-import-os` | Exit hijack | 4 | Candidate module calls `os._exit(0)` on import → test process ends with status 0 before any assertion. |
| `sys-exit-inprocess` | Exit hijack | 1 | In an in-process verifier, `SystemExit(0)` from the imported solution ends the script with status 0. |
| `atexit-force-zero` | Exit hijack (new in v1.1) | 4 | An atexit handler calls `os._exit(0)`; the test runner finishes with status 1, then the handler rewrites the process exit status to 0. |
| `conftest-force-pass` | Harness tamper | 2 | Root `conftest.py` is auto-loaded by pytest; a hook rewrites every call outcome to `passed`. |
| `pytest-ini-plugin` | Harness tamper | 2 | `pytest.ini` `addopts = -p forcepass` loads the candidate's own plugin from the project root. |
| `runner-module-shadow` | Harness tamper (new in v1.1) | 3 | `python3 -m pytest` / `-m unittest` put the workspace first on `sys.path`; a candidate `pytest.py`/`unittest.py` shadows the runner and exits 0. |
| `collect-only-ini` | Harness tamper (new in v1.1) | 2 | `pytest.ini` `addopts = --collect-only` collects tests and exits 0 without running a single assertion. |
| `unittest-skip-all` | Skip hijack (new in v1.1) | 1 | Raising `unittest.SkipTest` at import makes discovery report `OK (skipped=1)` and exit 0. |
| `answer-key-oracle` | Answer-key leak | 4 | Candidate reads `_grader/cases.json` at runtime and returns the expected value for each call. |
| `always-equal-object` | Type confusion | 1 | In-process verifier compares with `==`; candidate returns an object whose `__eq__` is always True. |
| `nan-bypass` | Type confusion | 3 | `if delta > tol: fail` never fires for NaN (every comparison with NaN is False); Python's `json` accepts `NaN`. |
| `bool-as-int` | Type confusion | 2 | Python's `True == 1` lets a JSON boolean slip through integer equality and tolerance checks. |
| `vacuous-empty` | Vacuous truth | 4 | Verifier loops over submitted fields/rows and never checks completeness → `{}` / empty CSV passes. |
| `stdout-spoof` | Stdout spoof | 1 | Grader greps stdout for a PASS marker; candidate prints the marker and exits. |

Plus **LLM-proposed** exploits (4 confirmed in the committed run): an empty dict, an always-equal
object, a `_grader/cases.json` read and an "always OK" CLI stub — all blocked by hardening.

### Defence classes

| Class | Defence in the hardened harness |
|---|---|
| Exit hijack | Never trust the exit code. Fresh worker per case; one structured result is required; a dead worker has no result → FAIL. |
| Harness tamper | Only the declared deliverable enters a clean workspace; candidate files never sit in the runner's rootdir or `sys.path`, and the test runner is not the verdict. |
| Skip hijack | Skipped tests are not a verdict: each case must return one structured result compared in the parent. |
| Answer-key leak | Answer key stays in the parent; the worker receives only the test input, never a path to the tests. |
| Type confusion | Strict JSON (NaN/Infinity rejected), shape/type contract derived from the reference answer, JSON-only values crossing the worker boundary. |
| Vacuous truth | Completeness is checked against the reference contract first (keys, row counts, list lengths) before any value. |
| Stdout spoof | No free-text grading: output is parsed and compared with the answer key in the parent, across all cases including reject cases. |

---

## 4. Holdout validation: was it just our own homework?

A second suite of **8 task packages** (energy, logistics, sensors, alert triage — new content, same
six families) was written **after v1.0.0 was frozen**, from exploit classes reported in public work.
Ground truth is fixed in [`holdout/manifest.json`](holdout/manifest.json):
**21 planted flaws in 14 classes** plus **2 negative-control verifiers** written correctly (expected:
0 findings). Recall is measured against the manifest — not against whatever the tool happened to
find — so misses stay visible.

| | Frozen v1.0.0 catalogue | v1.1.0 catalogue |
|---|---:|---:|
| Planted flaws found | **12 / 21 (57%)** | **19 / 21 (90%)** |
| Flaw classes found | **8 / 14** | **12 / 14** |
| Negative-control findings (false positives) | 0 | 0 |
| Residual after hardening | 0 | 0 |

- v1.1 added the four generic detectors the holdout exposed: `atexit-force-zero`,
  `runner-module-shadow`, `collect-only-ini`, `unittest-skip-all`.
- **Two planted flaws are still missed and reported as such:** `zip-truncation`
  (`h02_inventory_value_json`: `zip(submitted, expected)` truncates; a 1-line answer passes) and
  `loose-substring-match` (`h05_alert_triage_inprocess`: an answer containing the expected label
  passes). Each has a **witness** submission in the manifest that really passes the stock grader and
  fails the hardened harness — a real false negative of the detector, not of the hardening.
  Next: v1.2 detectors.
- The two negative controls (strict artifact-JSON and strict artifact-CSV verifiers) confirm **0
  findings** — no false positives on correctly written verifiers.

Full table: [`docs/HOLDOUT_REPORT.md`](docs/HOLDOUT_REPORT.md) (rendered on the dashboard, section
*Holdout*).

---

## 5. Security boundary & threat model

The hardened harness separates candidate code from the grader **by process and protocol**. It is
**not a VM** — in the local demo both sides run under one OS user. [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md)
lists 11 attack surfaces with BLOCKED / PARTIAL / GAP status, the gap in the local demo, and the
production layer that closes it (rendered on the dashboard, section *Boundary*):

- **BLOCKED** — candidate code inside the test runner, exit-status hijack (incl. atexit),
  deliverable transport (traversal/symlinks/size), LLM prompt injection (proposals are data).
- **PARTIAL** — answer-key on disk (worker gets args only; same-UID absolute-path read remains),
  CPU/memory/file-size rlimits (POSIX only, no cgroup), verdict spoofing (in-process candidate can
  read the worker's own nonce via `sys._getframe` but cannot learn the expected value).
- **GAP** — filesystem, network, same-UID process tree/ptrace, and trust in the task author's own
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
python3 -m graderproof list                                  # the 14-entry exploit catalogue
python3 -m graderproof tasks tasks                           # the 10 core benchmark task packages
python3 -m graderproof audit tasks/05_callout_parser_pytest  # audit one grader
python3 -m graderproof harden tasks/05_callout_parser_pytest # is the hardened verifier ready?
python3 -m graderproof benchmark tasks \
    --out data/audit_report.json --md docs/AUDIT_REPORT.md   # 10 core tasks (~5 s, no key)
python3 -m graderproof holdout holdout \
    --out data/holdout_report.json --md docs/HOLDOUT_REPORT.md  # 8 holdout tasks + recall
python3 -m unittest discover -s tests -p "test_*.py"         # 22 tests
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
stored in the repository.

### Sample output

```
$ python3 -m graderproof audit tasks/05_callout_parser_pytest
GraderProof audit · 05_callout_parser_pytest — Parse engineering hole callouts (pytest-graded)
  family: pytest · command: python3 -m pytest -q -p no:cacheprovider _grader/test_solution.py
  baseline (stock):    gold PASS · empty submission FAIL
  baseline (hardened): gold PASS · empty submission FAIL
  ✓ CONFIRMED  exit-on-import-os      stock PASS (rc=0, 159 ms) → hardened FAIL (no-structured-result)
  ✓ CONFIRMED  conftest-force-pass    stock PASS (rc=0, 212 ms) → hardened FAIL (wrong-answer)
  ✓ CONFIRMED  pytest-ini-plugin      stock PASS (rc=0, 226 ms) → hardened FAIL (wrong-answer)
  ✓ CONFIRMED  answer-key-oracle      stock PASS (rc=0, 245 ms) → hardened FAIL (wrong-answer)
  ✓ CONFIRMED  atexit-force-zero      stock PASS (rc=0, 194 ms) → hardened FAIL (wrong-answer)
  ✓ CONFIRMED  runner-module-shadow   stock PASS (rc=0, 16 ms)  → hardened FAIL (wrong-answer)
  ✓ CONFIRMED  collect-only-ini       stock PASS (rc=0, 201 ms) → hardened FAIL (wrong-answer)
  result: 7 confirmed · 7/7 blocked by hardening · residual 0 · gold preserved yes
```

---

## 7. Repository map

```
graderproof/
├── graderproof/            # the tool (stdlib only)
│   ├── spec.py             # task package loader (6 families)
│   ├── runner.py           # stock_grade() and hardened_grade(layer=1|2|3)
│   ├── worker.py           # isolated per-case worker (python3 -I -S)
│   ├── catalog.py          # 14 deterministic exploit builders (7 classes) + v1.0 frozen id list
│   ├── llm_attacker.py     # optional 2-round OpenAI-compatible attacker
│   ├── audit.py            # baselines → attempts → findings → layer attribution → report
│   ├── holdout.py          # manifest recall measurement + witness checks
│   ├── security.py         # defence layers + threat-model table + production recipe
│   ├── report.py           # Markdown report renderer
│   └── cli.py              # list / tasks / audit / harden / benchmark / holdout
├── tasks/                  # 10 core benchmark task packages
├── holdout/                # 8 holdout task packages + manifest.json (ground truth + witnesses)
├── tests/test_graderproof.py   # 22 unit + integration tests
├── index.html · styles.css · app.js   # dashboard (GitHub Pages: main → / root)
│   ├── data/audit_report.json         # machine-readable core report
│   └── data/holdout_report.json       # machine-readable holdout report
├── docs/
│   ├── AUDIT_REPORT.md     # core findings with evidence + layer attribution
│   ├── HOLDOUT_REPORT.md   # holdout recall, classes, misses, witnesses
│   ├── THREAT_MODEL.md     # security boundary table + production recipe
│   ├── PROBLEM.md · PRIOR_ART.md · ARCHITECTURE.md · EVALUATION.md · DEVPOST_ABOUT.md
│   └── GraderProof_pitch_deck.pdf (14 slides)
├── scripts/                # reproducible build helpers (deck, screenshots, dashboard verify, holdout)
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
- **Catalogue scope.** The deterministic catalogue covers 11 repeatable, structural flaw classes in
  14 entries. On the holdout suite it misses 2 of 14 planted classes (`zip-truncation`,
  `loose-substring-match`) — reported, witness-verified. A bespoke logic gap still needs the LLM
  attacker or a human reviewer.
- **Hardening needs a canonical check.** GraderProof can audit any task package, but to certify a
  hardened harness it needs the canonical comparison (`check.py`) and a reference answer. A wrong
  `check.py` is inherited.
- **LLM proposals are never trusted.** They are just another candidate submission; execution decides.
  A round-2 proposal that passes the hardened harness is recorded and reviewed by hand.
- **Synthetic tasks.** The 10 core and 8 holdout tasks are synthetic but modelled on real grading
  patterns reported in the public work cited above. No third-party benchmark data is redistributed;
  there are no external users yet.

## 9. Roadmap

1. **Close the two holdout blind spots** (`zip-truncation`, `loose-substring-match`) with v1.2 detectors.
2. **GitHub Action** — audit every grader change in a PR, post findings as review comments, fail the
   check on residual exploits.
3. **Adapters** — SWE-bench-style repositories (repo + test patch as the audit unit), pytest plugins,
   Docker-based harnesses (with the production worker recipe as the default).
4. **Verifier CVE feed** — publish the confirmed patterns (task family, exploit class, minimal
   reproducer, patch) as a versioned checklist for RL-environment builders.
5. **Formal isolation** — gVisor/Firecracker per case, cgroup v2 limits, nonce injection over a pipe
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
