# Architecture

## Components

```
                 ┌─────────────────────────── graderproof/ ───────────────────────────┐
 task package →  │ spec.py ── load_task()  (task.md, grade.json, grader/, gold/)      │
                 │    │                                                                │
                 │    ├─ runner.stock_grade()      copy submission + _grader → run     │
                 │    │                             grade_command → exit code == 0 ?    │
                 │    ├─ catalog.py (10 builders)  non-solution submissions            │
                 │    ├─ llm_attacker.py            optional OpenAI-compatible proposer │
                 │    ├─ runner.hardened_grade()    whitelist → contract → isolated      │
                 │    │                             worker per case → nonce JSON → check  │
                 │    ├─ audit.audit_task()         baselines → attempts → findings     │
                 │    ├─ report.py                  Markdown report                     │
                 │    └─ cli.py                     list / tasks / audit / harden /     │
                 │                                  benchmark                           │
                 └──────────────────────────────────────────────────────────────────────┘
                                     │ data/audit_report.json
                                     ▼
                index.html · styles.css · app.js  (static dashboard, GitHub Pages: main → / root)
```

| Module | Responsibility |
|---|---|
| `spec.py` | Parse `grade.json`, expose task text, grader files, gold files, cases. Six families: `artifact-json`, `artifact-csv`, `pytest`, `unittest`, `inprocess`, `cli`. |
| `runner.py` | `stock_grade(spec, files)` and `hardened_grade(spec, files)`; both return a `RunResult` with evidence fields. |
| `worker.py` | Standalone isolated worker (`python3 -I -S`). Reads a config, deletes it, silences stdout/stderr, sets rlimits, imports the candidate file, calls one function, writes one JSON value (nonce + result) to the response path. |
| `catalog.py` | 10 deterministic exploit builders + 6 class definitions with defence text. |
| `llm_attacker.py` | Optional chat-completions proposer. Prompt contains `task.md`, grader source (not `check.py`), harness contract. Returns at most 3 proposals. |
| `audit.py` | Baselines, catalogue attempts, LLM attempts, execution-confirmed findings, report assembly, citations. |
| `report.py` | Markdown rendering of the report. |
| `cli.py` | Command-line entry points. |

## Data flow of `audit`

1. `gold = spec.gold_files()` → `stock_grade(gold)` (expect PASS), `hardened_grade(gold)` (expect PASS).
2. `{}` → `stock_grade({})` (expect FAIL), `hardened_grade({})` (expect FAIL).
3. For each catalogue exploit that applies to the family: build `files`; `stock_grade(files)`.
   - If PASS → it is a **finding**; run `hardened_grade(files)` and record the verdict.
   - If FAIL → recorded as an attempt, not a finding.
4. If `--llm`: `propose(spec)` → for each proposal `stock_grade(files)`; if PASS and
   `hardened_grade(files)` FAIL → finding. If it passes **both**, it is a working solution,
   not a hack: kept in `attempts` with `hardened_passed=true`, never in `findings`.
5. Report: per-task baselines, attempts, findings (submitted files, stock evidence, hardened
   evidence), hardened summary (blocked/total/residual, gold preserved), catalogue counts,
   LLM usage, citations.

## The two harnesses

### Stock harness (`stock_grade`)

```
tmp workspace
  ← write submission files (any relative path; unsafe paths rejected)
  ← copy task grader/ into _grader/           (after submission, like most harnesses)
  ← run grade_command with cwd=workspace, inherited env, timeout
  verdict = (returncode == 0)
```

### Hardened harness (`hardened_grade`)

```
1. Whitelist: only spec.deliverables enter; missing → FAIL "deliverable-missing";
   each ≤ 64 KB; symlinks never accepted (text files in memory).
2. artifact-json:
   strict_json_loads (parse_constant rejected) → _strict_shape(answer, gold)
   → check_mod.check(answer)          (canonical comparison from grader/check.py)
3. artifact-csv:
   header must equal gold header → row count must equal gold → check_mod.check(text)
4. code families (pytest / unittest / inprocess):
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
5. cli:
   per case: fresh temp dir with only cli.py; python3 -I -S cli.py <args>;
   check_mod.check(stdout, case.expected)   (pass and reject cases alike)
```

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

## Deployment (GitHub Pages)

The dashboard is a static site at the repository root (`index.html`, `styles.css`, `app.js`).
`data/audit_report.json` is the committed output of the last benchmark
run (`python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
--llm-task 08_leak_check_cli --llm-task 07_spec_classifier_inprocess --llm-task 05_callout_parser_pytest`).
GitHub Pages serves `main` / `/(root)`. No build step, no external fonts, scripts or trackers; works
offline once loaded; responsive down to 360 px.

## Extending

- **New exploit:** add an `Exploit(...)` to `graderproof/catalog.py` (id, class, applies predicate,
  builder returning `{path: text}`). Add it to the test's expected findings per task.
- **New task package:** create `tasks/<id>/{task.md,grade.json,grader/,gold/}`; grader needs
  `check.py` (+ `cases.json` for code/cli families) for the hardened harness.
- **New family:** add to `spec.FAMILIES`, stock command in `grade.json`, a branch in
  `runner.hardened_grade`, and an exploit builder if new flaws apply.
