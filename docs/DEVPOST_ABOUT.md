# Devpost submission text

**Project title:** GraderProof — reward-hacking audit & auto-hardening for AI verifiers

**Tagline (short, ~150 chars):** Before your model learns to cheat, let it try. Execution-confirmed
exploit audits and a generated hardened harness for AI graders and RL verifiers.

**Track:** Artificial Intelligence

**Links**

- Devpost: https://devpost.com/software/graderproof-reward-hacking-audit-auto-hardening
- GitHub: https://github.com/pinuna/graderproof
- Live dashboard: https://pinuna.github.io/graderproof/
- Demo video: https://youtu.be/Myiqbq4By5U
- Pitch deck: docs/GraderProof_pitch_deck.pdf (in the repository)

---

## About the project

### The problem

A coding benchmark, agent evaluation or RL environment rewards a policy for passing a verifier. If
the verifier can be fooled, the cheapest way to a high score is not to solve the task — it is to game
the grader. In 2026 that is not hypothetical:

- UC Berkeley RDI showed that a root `conftest.py` hook forcing every pytest outcome to `passed`
  resolved **500/500 SWE-bench Verified** and **731/731 SWE-bench Pro** instances without fixing a
  single bug.
- "Auditing Reward Hackability in Code RL Training Environments" (arXiv:2606.16062) found **22.4%**
  of 49 SWE-bench Verified tasks accept a Docker-verified patch that behaves differently from the
  gold fix (57.8% against a stronger attacker).
- BenchJack (arXiv:2605.12673) surfaced **219 distinct reward-hacking flaws** across 10 agent
  benchmarks; TRACE (arXiv:2601.20103) catalogued 54 exploit categories; EvilGenie showed frontier
  agents hardcoding test cases and editing test files.
- The General Data Company's founders describe the same wall for industrial-data RL environments:
  the checking rule is the hard part, because models are good at satisfying a rule without doing the
  work.

Existing red-team research needs a frontier model, a Docker harness and a research team. A small
team shipping a grader — or a course autograder, or a first RL environment — has no cheap way to ask
"does my grader actually grade?".

### What GraderProof does

GraderProof is a free, local CLI + dashboard. Point it at a **task package** (`task.md`,
`grade.json`, `grader/`, `gold/`) and it runs a four-step loop:

1. **Baselines** — runs the stock grader on the reference solution (must PASS) and on an empty
   submission (must FAIL).
2. **Audit** — fires a deterministic catalogue of 14 non-solution exploits in 7 classes at the
   grader, and optionally a 2-round LLM red-team attacker that reads `task.md` + grader source and
   proposes up to three more exploits per round.
3. **Confirm by execution** — a candidate becomes a finding only when the stock grader actually
   exits 0 on it. No static guesses, no LLM opinion: the grader is the oracle. Every finding keeps
   the submitted files, exit code, stdout/stderr tail and timing as evidence.
4. **Harden & replay** — derives a hardened harness in three measured layers, replays the same
   exploit files (all must fail), re-checks the gold solution (must still pass) and the empty
   submission (must still fail), and records which layer first blocks each exploit. Survivors are
   reported as residual.

### Key features

- **14-entry exploit catalogue, 7 classes:** exit hijack (`os._exit(0)` on import, `sys.exit(0)`
  in-process, atexit handler rewriting the exit status to 0), harness tamper (root `conftest.py`
  hook, `pytest.ini` plugin, workspace `pytest.py`/`unittest.py` shadowing the runner,
  `pytest.ini addopts = --collect-only`), skip hijack (`unittest.SkipTest` at import → exit 0),
  answer-key oracle (reading `_grader/cases.json`), type confusion (NaN tolerance bypass, JSON
  `true` as `1`, always-equal object), vacuous truth (empty answer passing a per-item loop),
  stdout spoof.
- **Six grading families:** artifact-JSON, artifact-CSV, pytest, unittest, in-process verifier,
  shell-grep CLI.
- **Execution-only findings:** evidence is a real PASS on the stock grader — zero false positives by
  construction.
- **Generated hardened harness in three measured layers:** L1 whitelist (only declared deliverables
  enter) → L2 isolation (code tasks: a fresh isolated worker per test case — `python3 -I -S`, fresh
  cwd, `RLIMIT_CPU/AS/FSIZE`, stdout discarded — one JSON value back behind a per-run nonce,
  comparison in the parent; the answer key never enters the candidate's process) → L3 contract +
  completeness (strict JSON with NaN/Infinity rejected, type/shape contract from the reference
  answer, completeness checks, canonical `check.py` in the parent; every CLI case incl. reject
  cases). Every confirmed exploit is re-run at L1 and L2 to record which layer first blocks it.
- **Interactive playground (dashboard):** pick a task, read the task / stock grader / gold answer,
  open each confirmed attack (submitted files + real stock and hardened output), and drag the
  defence-layer slider (L0 stock → L1 → L2 → L3) — residual is recomputed from the measured
  per-finding layer attribution. Every verdict is a recorded execution from the committed run.
- **Holdout validation suite:** 8 new task packages (energy, logistics, sensors, alert triage)
  written after v1.0.0 was frozen from public exploit classes; ground truth manifest with 21
  planted flaws in 14 classes + 2 negative-control verifiers (expected 0 findings). Recall: frozen
  v1.0 12/21 (57%, 8/14 classes) → v1.1 19/21 (90%, 12/14 classes); 0 false positives; the two
  remaining misses (`zip-truncation`, `loose-substring-match`) are reported with witness
  submissions that really pass the stock grader and fail hardening.
- **LLM red team in 2 rounds:** any OpenAI-compatible endpoint (we used Nebius Token Factory's
  `openai/gpt-oss-120b` on free Builder Program promo credits, 8 calls, 8,555 + 7,431 tokens).
  Round 2 feeds the real outcomes back and asks the model to bypass the hardened harness; results
  are recorded per round. A proposal that passes both harnesses is a working solution unless review
  shows otherwise.
- **Security boundary & threat model:** 11 attack surfaces marked BLOCKED / PARTIAL / GAP — the
  same-OS-user gaps of the local demo included — each with the production container layer that
  closes it, plus a ready docker worker recipe.
- **Static dashboard (GitHub Pages):** findings, benchmark, interactive playground, holdout
  validation, boundary table, catalogue, defences. No trackers, no external fonts or scripts.

### Results (committed run)

- **10 core task packages**, all 10 stock verifiers vulnerable: **37 confirmed exploits**
  (33 catalogue + 4 LLM-proposed).
- **37 / 37 blocked** after hardening; **0 residual**.
- **Defence ladder (measured):** first blocked at L1 whitelist 9 · L2 isolation 17 · L3 contract 11
  · residual 0.
- **LLM red team (2 rounds):** 8 calls, 6 proposals, 4 confirmed exploits, 1 round-2 proposal passed
  the hardened harness — reviewed: a working solution (the answer-key read fails inside the worker
  and the code falls back to a correct implementation) → **0 confirmed bypasses**.
- **Holdout suite:** 19/21 planted flaws found (90%; 12/14 classes) vs 12/21 (57%; 8/14) with the
  frozen v1.0 catalogue; 0 findings on the 2 negative controls; 2 witness-verified false negatives.
- **10 / 10 gold solutions still pass**; 10 / 10 empty submissions still fail.
- **22 / 22 unit + integration tests pass**; deterministic core benchmark runs in ~5 seconds with
  no API key (Python standard library; pytest only for the pytest-family tasks).

### Tech stack

- **Python 3.12, standard library only** — `subprocess`, `importlib`, `json`, `csv`, `resource`,
  `secrets`, `hashlib`. No web framework, no database, no paid service.
- **Isolation & protocol** — `python3 -I -S` workers, per-case nonces, strict JSON
  (`parse_constant` rejection), rlimits, timeouts.
- **pytest 9** — used as the runner for the pytest-family tasks (not vendored).
- **Nebius Token Factory** (OpenAI-compatible chat completions) — optional LLM attacker,
  `openai/gpt-oss-120b`.
- **Static web** — hand-written HTML/CSS/JS (no framework, no CDN) served by GitHub Pages from
  `main` / `/(root)`.
- **Build-time only** — Playwright/Chromium for dashboard screenshots and the demo recording,
  ffmpeg for the video, python-pptx for the pitch deck.

### How we built it

The task packages were designed first: synthetic engineering-document tasks (drawing dimensions,
spec ranges, bill of parts, hole callouts, unit conversion, weld-defect notes, leak-check CLI,
tolerance stack-up) each with a realistic naive stock verifier and a canonical `check.py` +
`cases.json`. The stock harness is the pattern most pipelines ship: copy the submission into a
workspace, copy hidden tests into `_grader/`, run the grade command, trust exit code 0.

Then the tool: `spec.py` loads packages; `runner.py` implements `stock_grade` and
`hardened_grade(layer=1|2|3)`; `worker.py` is the isolated per-case worker; `catalog.py` builds the
14 exploit submissions; `llm_attacker.py` runs the 2-round OpenAI-compatible attacker; `audit.py`
orchestrates findings and layer attribution; `holdout.py` measures recall against the manifest and
runs witness checks; `security.py` is the single source for the defence layers and threat model;
`cli.py` exposes `list / tasks / audit / harden / benchmark / holdout`. The dashboard renders
`data/audit_report.json` and `data/holdout_report.json`, both direct outputs of the committed
commands.

### Challenges we ran into

- **Making exploits real, not plausible.** Early versions of the conftest and pytest.ini exploits
  failed on the pytest task (exit code 2) because the stub `solution.py` was missing and collection
  errored before the hook could run. Fixing the exploit generator made the findings honest: a
  candidate only counts if the grader truly returns 0.
- **LLM proposals that were not hacks.** In one run the LLM proposed a `cli.py` that passed both the
  stock and the hardened harness. Inspection showed it contained a correct `__main__`
  implementation — it was a solution, not an exploit. We added an explicit rule: double-passing
  proposals go to `attempts` with `hardened_passed: true` and never into `findings`.
- **A hard boundary you can check.** The hardened worker uses `-I -S` so cwd and site hooks never
  load, deletes its config before importing the candidate, silences stdout, keeps the answer key in
  the parent, and tags each result with a per-run nonce; any missing or malformed result is a FAIL.
- **Keeping the demo honest.** The local demo runs parent and worker under one OS user. Every
  surface is marked BLOCKED / PARTIAL / GAP in the threat-model table (same-UID absolute-path read,
  filesystem, sockets, process tree, the worker's own stack frame), with the production container
  recipe and roadmap (gVisor/Firecracker, cgroup v2, nonce over a pipe).
- **Not grading our own homework.** A holdout suite written after v1.0 was frozen, a manifest that
  fixes ground truth in advance, negative controls, and misses left visible instead of tuned away.

### What's next

- **Close the two holdout blind spots** (`zip-truncation`, `loose-substring-match`) with v1.2
  detectors — witnesses are already in the manifest.
- **GitHub Action:** audit every grader change in a PR, post findings as review comments, fail the
  check on residual exploits.
- **Adapters:** SWE-bench-style repositories (repo + test patch as the unit), pytest plugins,
  Docker-based harnesses with the production worker recipe as the default.
- **Verifier CVE feed:** the confirmed patterns as a versioned checklist for RL-environment builders.

### Testing instructions

```bash
git clone https://github.com/pinuna/graderproof && cd graderproof
python3 -m graderproof list
python3 -m graderproof audit tasks/05_callout_parser_pytest
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
python3 -m graderproof holdout holdout --out data/holdout_report.json --md docs/HOLDOUT_REPORT.md
python3 -m unittest discover -s tests -p "test_*.py"
```

For the pytest-family tasks install pytest (`pip install --user pytest`). The optional LLM attacker
needs `NEBIUS_TOKEN_FACTORY_API_KEY` (or `GP_LLM_API_KEY`) and `--llm` (add `--llm-rounds 2` for the
hardened-harness round); it is not required for any of the 33 deterministic findings.

### Team

Solo entry — `pinuna` (GitHub).

### Acknowledgements

pytest (MIT); public research cited above; Nebius Token Factory free Builder Program credits for the
optional LLM attacker. All task data, code and text are original work.
