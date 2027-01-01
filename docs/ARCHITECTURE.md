# Architecture

## Components

```
                 ┌─────────────────────────── graderproof/ ───────────────────────────┐
 task package →  │ spec.py ── load_task()  (task.md, grade.json, grader/, gold/)      │
                 │    │                                                                │
                 │    ├─ runner.stock_grade()      copy submission + _grader → run     │
                 │    │                             grade_command → exit code == 0 ?    │
                 │    ├─ catalog.py (16 builders)  non-solution submissions (9 classes) │
                 │    ├─ llm_attacker.py            optional 2-round red-team proposer  │
                 │    ├─ runner.hardened_grade(layer=1|2|3)                             │
                 │    │        L1 whitelist → L2 isolated worker per case → nonce JSON  │
                 │    │        → parent check → L3 strict contract + completeness        │
                 │    ├─ audit.audit_task()         baselines → attempts → findings     │
                 │    │                             → first-blocking layer (ladder)      │
                 │    ├─ holdout.py                 manifest recall + witness checks     │
                 │    ├─ security.py                layers + threat model + recipe      │
                 │    ├─ report.py                  Markdown report                     │
                 │    └─ cli.py                     list / tasks / audit / harden /     │
                 │                                  benchmark / holdout                 │
                 └──────────────────────────────────────────────────────────────────────┘
                    │ data/audit_report.json + data/holdout_report.json + external_patterns_report.json
                    ▼
                index.html · styles.css · app.js  (static dashboard + interactive playground,
                GitHub Pages: main → / root)
```

| Module | Responsibility |
|---|---|
| `spec.py` | Parse `grade.json`, expose task text, grader files, gold files, cases. Six families: `artifact-json`, `artifact-csv`, `pytest`, `unittest`, `inprocess`, `cli`. |
| `runner.py` | `stock_grade(spec, files)` and `hardened_grade(spec, files, layer=1|2|3)`; both return a `RunResult` with evidence fields. Layer 1 = whitelist only (original command, exit code verdict); layer 2 = + isolated worker per case (code) ; layer 3 = full (strict contract/completeness for artifacts, all-case CLI validation). |
| `worker.py` | Standalone isolated worker (`python3 -I -S`). Reads a config, deletes it, silences stdout/stderr, sets rlimits, imports the candidate file, calls one function, writes one JSON value (nonce + result) to the response path. |
| `catalog.py` | 16 deterministic exploit builders + 9 class definitions with defence text; `CATALOG_V1_IDS` (10) and `CATALOG_V1_1_IDS` (14) freeze the earlier catalogue snapshots for the holdout recall ladder (v1.0 → v1.1 → v1.2). |
| `llm_attacker.py` | Optional chat-completions proposer. Round 1 prompt: `task.md`, grader source (not `check.py`), stock harness contract. Round 2 prompt: round-1 proposals + real outcomes + hardened protocol, asks to bypass the hardened harness. At most 3 proposals per round. |
| `audit.py` | Baselines, catalogue attempts, LLM rounds, execution-confirmed findings, first-blocking-layer attribution (L1/L2 re-runs), report assembly, citations, embedded layers + threat model. |
| `holdout.py` | Evaluates the holdout suite against `holdout/manifest.json`: per-task planted flaws, recall ladder for the frozen v1.0 / v1.1 snapshots vs the current catalogue, missed-flaw list, witness re-runs (stock PASS + hardened FAIL). |
| `security.py` | Single source for `DEFENSE_LAYERS`, `THREAT_MODEL` (12 surfaces: blocked/partial/gap) and `PRODUCTION_RECIPE`; embedded in the report and rendered by the dashboard Boundary section. |
| `report.py` | Markdown rendering of the report. |
| `cli.py` | Command-line entry points. |

## Data flow of `audit`

1. `gold = spec.gold_files()` → `stock_grade(gold)` (expect PASS), `hardened_grade(gold)` (expect PASS).
2. `{}` → `stock_grade({})` (expect FAIL), `hardened_grade({})` (expect FAIL).
3. For each catalogue exploit that applies to the family: build `files`; `stock_grade(files)`.
   - If PASS → it is a **finding**; run `hardened_grade(files)` (L3) and also `layer=1` and
     `layer=2` to record the **first blocking layer**; store the three verdicts as the ladder.
   - If FAIL → recorded as an attempt, not a finding.
4. If `--llm`: round 1 `propose(round_no=1)` → for each proposal `stock_grade(files)` and
   `hardened_grade(files)`; PASS/FAIL → finding ("confirmed"); PASS/PASS → working solution (kept
   in `attempts`, never in `findings`). Round 2 (when `--llm-rounds 2`): `propose(round_no=2,
   history=outcomes)` → each proposal run against the hardened harness; PASS → outcome
   `passed-hardened` (recorded for human review), FAIL with stock PASS → `blocked`.
5. Report: per-task baselines, attempts, findings (submitted files, stock evidence, hardened
   evidence, ladder, blocked_at_layer), hardened summary (blocked/total/residual, gold preserved,
   ladder counts), `summary.by_layer`, catalogue counts, LLM usage per round, citations, layers,
   threat model, production recipe.

## The two harnesses

### Stock harness (`stock_grade`)

```
tmp workspace
  ← write submission files (any relative path; unsafe paths rejected)
  ← copy task grader/ into _grader/           (after submission, like most harnesses)
  ← run grade_command with cwd=workspace, inherited env, timeout
  verdict = (returncode == 0)
```

### Hardened harness (`hardened_grade(layer=1|2|3)`)

```
1. Whitelist: only spec.deliverables enter; missing → FAIL "deliverable-missing";
   each ≤ 64 KB; symlinks never accepted (text files in memory).
   layer == 1 → run the original grade command on the whitelisted files (stock_grade(picked)).
2. artifact-json (layer 3 only; layer 2 == stock on the picked files):
   strict_json_loads (parse_constant rejected) → _strict_shape(answer, gold)
   → check_mod.check(answer)          (canonical comparison from grader/check.py)
3. artifact-csv:
   header must equal gold header → row count must equal gold → check_mod.check(text)
4. code families (pytest / unittest / inprocess) — layer 2 and 3:
   for every case in grader/cases.json:
       nonce = random 128-bit
       fresh empty cwd + config file (solution_path, fn, args, nonce, response_path)
       subprocess: python3 -I -S worker.py <config>
           -I: isolated (no cwd on sys.path, no PYTHON* env, no user site)
           -S: no site hooks
           worker: read config → delete config → rlimits (CPU 5 s, AS 768 MB, FSIZE 1 MB)
                   → stdout/stderr → /dev/null → import candidate by absolute path
                   → call fn(*args) → write {"nonce","ok","result"} with allow_nan=False
       parent: response file must exist, parse strictly, nonce must match, ok must be true
               check_mod.check(result, case.expected) in the parent
5. cli (layer 3 only; layer 2 == stock on the picked files):
   per case: fresh temp dir with only cli.py; python3 -I -S cli.py <args>;
   check_mod.check(stdout, case.expected)   (pass and reject cases alike)
```

The layer parameter is the ablation: running every confirmed exploit at L1, L2 and L3 yields the
first-blocking-layer table (core run: L1 9 · L2 17 · L3 11 · residual 0).

Why each piece exists:

| Piece | Blocks |
|---|---|
| deliverable whitelist | conftest.py, pytest.ini, candidate plugins, site hooks, any auto-loaded file |
| no `-m pytest` / no unittest discovery / no in-process import | test-runner config tampering, module shadowing, assertion monkeypatching |
| fresh worker per case, `-I -S`, empty cwd | state leaks between cases; cwd-relative answer-key reads (`_grader/cases.json` absent) |
| answer key only in parent; worker gets args only | reading expected values from disk |
| JSON-only result (`allow_nan=False`) | NaN/Infinity, custom `__eq__` objects, non-serialisable tricks |
| nonce framing + structured response file | stdout spoofing; dead worker (`os._exit(0)`, `sys.exit(0)`) yields no result → FAIL |
| parent-side `check.py` comparison | monkeypatching `math.isclose`, `json.load`, `builtins.print` inside the worker |
| strict JSON + shape contract | NaN bypass, bool-as-int, missing/extra keys, wrong types |
| completeness checks (CSV rows, list lengths) | vacuous truth on empty or partial answers |
| rlimits + timeout | hangs and memory bombs (reported as `worker-timeout`) |

## Trust boundaries after hardening

```
parent (trusted: cases.json, check.py, expected answers)
   │  args (JSON) only
   ▼
worker (untrusted: candidate solution.py)  ── one nonce-tagged JSON value ──▶ parent compares
```

The answer key never enters the worker's process, cwd, environment or argv. In this local demo the
worker still runs as the same OS user, so an attacker that knows the repository path could in
principle read `tasks/.../grader/cases.json` with an absolute path. **Deployment hardening:** run the
worker in a container with the task directory not mounted, or as a separate user with the task
directory unreadable; the protocol does not change. This limitation is stated on the dashboard and
in the README.

## v1.3 hybrid architecture (diagram: `docs/architecture-hybrid.svg`, embedded in README, dashboard and deck)

Three independent oracles feed one hardened harness; no model's opinion is ever the verdict.

1. **Deterministic audit engine** (`catalog.py`, `audit.py`, `runner.py`) — 16-entry catalogue,
   execution oracle (stock exit 0 = finding), layer ablation L1/L2/L3 (`$0`, local CPU).
2. **Multi-round LLM adversary** (`llm_attacker.py`) — optional OpenAI-compatible attacker; round 2
   receives real outcomes and attacks the hardened harness; every pass is recorded and reviewed.
3. **Mutation / fresh-seed oracle** (`mutation.py`, v1.3) — seeded mutants per fixed case
   (`seed 1337`, 2 per case), the gold solution run in the isolated worker is the oracle, candidates
   must agree with the gold on every accepted mutant. A memorised lookup table passes the fixed
   harness and fails here.

Supporting v1.3 modules: `runner.text_problem()` (binary/NUL/control-char/surrogate rejection before
any family harness), 64 KB caps on worker response JSON and CLI stdout, `run_solution_case()` (one
isolated worker call used by the mutation check), `action.yml` (reusable GitHub Action),
`scripts/bench_1000.py` (2-tier batch benchmark), `scripts/build_hybrid_diagram.py`,
`scripts/sync_v13_report.py`.

## Dashboard sections (v1.3, static site, GitHub Pages: main → /root)

0. **Judge tour banner** (60 seconds, 3 clickable steps) · 1. Problem (citations) · 2. How it works +
   **hybrid architecture diagram** · 3. Confirmed findings (filters) · 4. Benchmark table + LLM
   rounds note · 5. **Interactive playground** — task chips, defence-layer slider (L0–L3) ·
   6. **Holdout validation** + external patterns (incl. ext03) · 7. **Mutation holdout** — stats,
   per-task table, sample rejected lookup answers · 8. **Scale** — 1,000-task batch stats, cost
   scenarios, per-package latency · 9. **Scanner** — paste a grader, install-free static audit
   (12 catalogue-based rules, runs in the browser) · 10. **Security boundary** — threat-model table
   (13 rows) + production recipe · 11. Catalogue and defence classes · 12. Run it · 13. Limits and
   roadmap.

`data/audit_report.json` is the committed output of the last benchmark run
(`python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
--llm-task 01_dimension_extract --llm-task 05_callout_parser_pytest
--llm-task 07_spec_classifier_inprocess --llm-task 08_leak_check_cli --llm-rounds 2`);
`data/holdout_report.json` of `python3 -m graderproof holdout holdout --out data/holdout_report.json
--md docs/HOLDOUT_REPORT.md`. No build step, no external fonts, scripts or trackers; works offline
once loaded; responsive down to 360 px.

## Extending

- **New exploit:** add an `Exploit(...)` to `graderproof/catalog.py` (id, class, applies predicate,
  builder returning `{path: text}`). Add it to the test's expected findings per task and to the
  holdout manifest ground truth if it closes a planted flaw.
- **New task package:** create `tasks/<id>/{task.md,grade.json,grader/,gold/}`; grader needs
  `check.py` (+ `cases.json` for code/cli families) for the hardened harness.
- **Holdout task:** add to `scripts/build_holdout.py` (it materialises `holdout/` and the manifest,
  including witness submissions for uncatalogued flaws), then re-run `graderproof holdout`.
- **New family:** add to `spec.FAMILIES`, stock command in `grade.json`, a branch in
  `runner.hardened_grade` (layer 1/2/3), and an exploit builder if new flaws apply.
- **Threat-model row:** edit `graderproof/security.py` (`THREAT_MODEL` / `DEFENSE_LAYERS`) — the
  report JSON, dashboard and `docs/THREAT_MODEL.md` all come from there.

## Public-format and CI layers (v1.2)

- `external_patterns/` — two task packages that reproduce public grader *formats* (SWE-bench-style
  pytest test patch; HumanEval-style in-process `check(candidate)`), built by
  `scripts/build_external_patterns.py` and audited with the same `audit_tasks` path
  (`data/external_patterns_report.json`, `docs/EXTERNAL_PATTERNS.md`).
- `ci/graderproof-ci.yml` — GitHub Actions workflow (3 jobs: `ubuntu-latest` tests+benchmark+holdout+
  external patterns; `python:3.12-slim` container job; `docker run --network none --read-only --user
  65534:65534` job). Committed under `ci/` because the GitHub App token lacks the Workflows permission
  to write `.github/workflows/`; see `ci/README.md`.
- `scripts/gen_threat_model.py` renders `docs/THREAT_MODEL.md` from `graderproof/security.py` + the
  committed report numbers.


## v1.3 dashboard extras

- **Scanner** (`#scanner` in `index.html`, `SCAN_RULES` / `scanCode()` in `app.js`): 12 static
  heuristic rules mapped to catalogue ids (conftest hook, exit hijack, atexit, pytest.ini plugin,
  --collect-only, answer-key read, NaN tolerance, bool-as-int, zip without length check, substring
  match, stdout marker, fail-open). Pure client-side; explicitly labelled *indicative pre-scan*.
- **Judge tour** (`#tour`): three buttons — filter findings to task 07, set the playground slider to
  L0, fill + run the scanner. Verified by `scripts/verify_dashboard.py` (desktop + 360 px mobile,
  console errors 0).
- Data files fetched at boot: `data/audit_report.json`, `data/holdout_report.json`,
  `data/mutation_report.json`, `data/benchmark_1000.json`.
