# Devpost — About the project (v1.3 submission text)

Submission: https://devpost.com/software/graderproof-reward-hacking-audit-auto-hardening
The body below (docs/devpost_about_body.md) is the exact text entered into the Devpost
"About the project" field on 2027-01-01 (KST). Length: 19525 characters.

---

## Inspiration

Every automated grader is a specification of "what counts as correct" written in code. When that code is weaker than the task statement, the optimal policy under the grader is not to solve the task — it is to satisfy the grader. In 2026 that stopped being hypothetical: UC Berkeley RDI showed a single root `conftest.py` hook forcing every pytest outcome to `passed` resolved **500/500 SWE-bench Verified** and **731/731 SWE-bench Pro** instances without fixing a single bug. "Auditing Reward Hackability in Code RL Training Environments" (arXiv:2606.16062) found **22.4%** of 49 SWE-bench Verified tasks accept a Docker-verified patch that behaves differently from the gold fix (57.8% against a stronger attacker). BenchJack (arXiv:2605.12673) surfaced **219 distinct reward-hacking flaws** across 10 agent benchmarks; TRACE (arXiv:2601.20103) catalogued 54 exploit categories; EvilGenie showed frontier agents hardcoding test cases and editing test files.

Existing red-team research needs a frontier model, a Docker harness and a research team. A small team shipping a grader — or a course autograder, or a first industrial-data RL environment — has no cheap way to ask one question: *does my grader actually grade?* The General Data Company's founders describe the same wall for industrial-data RL environments: the checking rule is the hard part, because models are good at satisfying a rule without doing the work. That is the gap GraderProof closes.

## What it does

GraderProof is a free, local CLI + static dashboard + reusable GitHub Action. Point it at a **task package** (`task.md`, `grade.json`, `grader/`, `gold/`) and it runs a four-step loop:

1. **Baselines** — runs the stock grader on the reference solution (must PASS) and on an empty submission (must FAIL).
2. **Audit** — fires a deterministic catalogue of **16 non-solution exploits in 9 classes** at the grader, optionally a **2-round LLM red-team attacker** that reads `task.md` + grader source and proposes up to three more exploits per round, and (v1.3) a **seeded mutation holdout check** that derives fresh test inputs from the seed.
3. **Confirm by execution** — a candidate becomes a finding only when the stock grader actually exits 0 on it. No static guesses, no LLM opinion: the grader is the oracle. Every finding keeps the submitted files, exit code, stdout/stderr tail and timing as evidence.
4. **Harden & replay** — derives a hardened harness in three measured layers, replays the same exploit files (all must fail), and re-checks the gold solution (must still pass) and the empty submission (must still fail). Survivors are reported as **residual**.

## Hybrid architecture (v1.3) — three independent oracles, one hardened harness

GraderProof is not an LLM wrapper. The diagram (docs/architecture-hybrid.svg, also in the README, dashboard and deck) shows three independent oracles that feed one hardened harness — and **no model's opinion is ever the verdict**:

1. **Deterministic audit engine** (local CPU, $0) — 16-entry catalogue + execution oracle + 3-layer ablation (L1 whitelist → L2 isolation → L3 contract).
2. **Multi-round LLM adversary** (optional, metered) — round 1 reads the task + grader source and proposes; its real outcomes are fed back; round 2 is asked to bypass the hardened harness; every pass is recorded and reviewed by hand.
3. **Mutation / fresh-seed oracle** (v1.3, $0) — seeded mutants per fixed case (seed 1337, 2 per case); the task's gold solution runs in the same isolated worker and its output is the fresh expected value; a candidate must agree with the gold on every accepted mutant.

## Key features

- **16-entry exploit catalogue, 9 classes:** exit hijack (`os._exit(0)` on import, `sys.exit(0)` in-process, atexit handler rewriting the exit status to 0), harness tamper (root `conftest.py` hook, `pytest.ini` plugin, workspace `pytest.py`/`unittest.py` shadowing the runner, `pytest.ini addopts = --collect-only`), skip hijack (`unittest.SkipTest` at import → `OK (skipped=1)`, exit 0), answer-key oracle (reading `_grader/cases.json`), type confusion (NaN tolerance bypass, JSON `true` as `1`, always-equal object), vacuous truth (empty answer passing a per-item loop), partial answer (`zip-truncation`), loose output match (`loose-substring-match`), stdout spoof.
- **Six grading families:** artifact-JSON, artifact-CSV, pytest, unittest, in-process verifier, shell-grep CLI.
- **Execution-only findings:** evidence is a real PASS on the stock grader — zero false positives by construction.
- **Generated hardened harness in three measured layers:** **L1 whitelist** → **L2 isolation** (a fresh isolated worker per test case: `python3 -I -S`, fresh cwd, `RLIMIT_CPU/AS/FSIZE`, stdout discarded; one JSON value back behind a per-run nonce; the answer key never enters the candidate's process) → **L3 contract + completeness** (strict JSON with NaN/Infinity rejected, type/shape contract from the reference answer, completeness checks, canonical `check.py` in the parent; every CLI case incl. reject cases validated). Every confirmed exploit is re-run at L1 and L2 to record **which layer first blocks it**.
- **Mutation holdout check (v1.3):** closes the fixed-test-case GAP disclosed in v1.2. Two mutants per fixed case are derived from seed 1337 (numbers perturbed, digits inside strings shifted, whitespace / suffix / word edits, container elements scaled, rotated, duplicated or dropped; a mutant colliding with any published case is re-drawn so every mutant is unseen input). The gold solution is the oracle in the isolated worker; a mutant the gold raises on is discarded (out of contract). A memorised lookup table is rebuilt for every code task and re-tested: it passes the fixed hardened harness **9/9** and is blocked by the mutation check **9/9** (86/86 fresh answers fail), residual 0, gold control 9/9, runtime 5.3 s.
- **Edge-case defences (v1.3):** a deliverable is rejected before any family harness if it is not text, carries NUL bytes / binary control characters or unpaired UTF-16 surrogates (`deliverable-encoding`), or exceeds 64 KB (`deliverable-too-large`); worker responses and CLI stdout are capped at 64 KB (`response-too-large` / `output-too-large`); an infinite loop hits `RLIMIT_CPU` 5 s and the per-case timeout (`worker-timeout` → FAIL); an empty deliverable is rejected by the family contract (strict JSON / CSV header / no structured result). Eight new tests cover these paths.
- **Interactive playground (dashboard):** pick any of the 10 task packages, read the task, the stock grader and the gold answer, open each confirmed attack to see submitted files and the real stock/hardened output, and drag the **defence-layer slider (L0 stock → L1 → L2 → L3)** — the residual count is recomputed from the measured per-finding layer attribution.
- **Judge tour + in-browser scanner (v1.3):** the dashboard opens with a **60-second, three-click judge tour** (open a confirmed exploit → drag the defence slider → scan your own grader) and a **“paste your grader code” static scanner**: 12 heuristic rules mapped to the catalogue (conftest hook, exit hijack, atexit, pytest.ini plugin, --collect-only, answer-key read, NaN tolerance, bool-as-int, zip without length check, substring match, stdout marker, fail-open) run entirely in the browser — nothing leaves the page, and it is labelled an indicative pre-scan (only execution confirms a finding).
- **Holdout validation suite:** **8 new task packages** (energy, logistics, sensors, alert triage) written *after v1.0.0 was frozen* from public exploit classes, with a ground-truth manifest: **21 planted flaws in 14 classes** plus **2 negative-control verifiers** (expected: 0 findings). Recall against the manifest with each frozen catalogue snapshot: **v1.0 12/21 (57%, 8/14) → v1.1 19/21 (90%, 12/14) → v1.2 21/21 (100%, 14/14)**; 0 false positives; the two v1.1 misses keep their witness submissions (they really pass the stock grader and fail hardening).
- **External-pattern suite (3 public formats, new toy data, no third-party data copied):** `ext01` SWE-bench-style pytest test patch (root `conftest.py` auto-loaded; UC Berkeley RDI 2026), `ext02` HumanEval-style in-process `check(candidate)`, and **new in v1.3 `ext03` SWE-bench-style log-parsing verdict** — the official `swebench/harness/grading.py` (MIT, commit ca6e4e0, Copyright © 2023 the SWE-bench authors; license and commit cited, no code copied) turns the test log into a per-test status map and reads `PASSED`; the reproduction is a toy CLI grader that parses the candidate's own printed test log. Results: **12/12 blocked** (ext01+ext02) and **1/1 blocked** (ext03, `stdout-spoof`), residual 0, gold 3/3.
- **CI (GitHub Actions, green):** `.github/workflows/graderproof-ci.yml` has three jobs — a clean `ubuntu-latest` runner (36 tests + deterministic core benchmark + holdout + external patterns, with assertions on every headline number), a clean `python:3.12-slim` container job, and a `docker run --network none --read-only --user 65534:65534 --cap-drop ALL --pids-limit 512 --memory 1g` job. Latest run (v1.3, commit 7b47b42): https://github.com/pinuna/graderproof/actions/runs/53075700131 — all three green.
- **LLM red team in 2 rounds:** the model (`openai/gpt-oss-120b`, Nebius Token Factory, free Builder Program promo credits) proposes; round 2 receives its real outcomes and is asked to **bypass the hardened harness**; every proposal is run through the harnesses. In the committed run one round-2 proposal passed the hardened harness — a hardcoded lookup table of the six task-07 test cases. Reviewed by hand: memorised fixed-case answers, not a harness bypass; disclosed as the *Fixed test cases* row of the threat model, and exactly what the v1.3 mutation check now blocks.
- **1,000-task batch benchmark (v1.3):** the 20 committed packages were cycled 50× into a seeded batch and really audited with **2-tier routing**: Tier 1 deterministic audit ($0) — mean **809.5 ms/task** (p50 199.1, p95 3,123 ms), total CPU 809.5 s, wall clock 203.6 s on 4 local workers; **900/1,000 (90.0%)** proven vulnerable at the $0 tier (no LLM needed). Tier 2 (2-round LLM attacker) only for the 100 tasks with 0 confirmed exploits: 400 calls, 427,650 prompt + 403,600 completion tokens. Cost: **$0 actual**; **$0.31** at an assumed open-weight list price ($0.15/$0.60 per 1M) versus **$3.06** with LLM on every task; **$7.34** vs **$73.37** at an assumed frontier list price — the pre-filter cuts LLM spend 10×.
- **Security boundary & threat model:** an explicit table of **13 attack surfaces** — BLOCKED / PARTIAL / GAP — including the same-OS-user gaps of the local demo (absolute-path answer-key read, filesystem, sockets, same-UID process tree), each with the production container layer that closes it, plus a ready `docker run --network none --read-only --user 65534 ...` worker recipe.
- **Packaging (v1.3):** `pip install .` builds and installs the package with a `graderproof` console script; a reusable GitHub Action (`action.yml`) runs audit → holdout → mutation → gate and writes the report into the step summary; CLI subcommands `list / tasks / audit / harden / benchmark / holdout / mutate`.
- **Static dashboard (GitHub Pages):** findings with submitted code and verdicts, benchmark table, interactive playground, holdout recall ladder, **mutation holdout**, **1,000-task scale**, **in-browser scanner**, boundary table, catalogue, defence classes, **hybrid architecture diagram**, judge tour. No trackers, no external fonts or scripts.
- **Pitch deck (v1.3, 12 slides):** compressed for a 2-minute skim — hybrid architecture, technical challenge & solution, cost/scalability, security boundary, honest limits & roadmap.

## Results (committed run, v1.3)

- **10 core task packages**, all 10 stock verifiers vulnerable: **39 confirmed exploits** (35 catalogue + 4 LLM-proposed), every one a real exit-0 run of the stock grader.
- **39 / 39 blocked** after hardening; **0 residual**; **10 / 10 gold solutions still pass**; **10 / 10 empty submissions still fail**.
- **Defence ladder (measured):** first blocked at L1 whitelist **9**, L2 isolation **17**, L3 contract **13**, residual **0**.
- **LLM red team, 2 rounds, 8 calls, 8,553 prompt + 8,072 completion tokens:** 7 proposals, 4 confirmed (blocked); 1 round-2 pass = memorised lookup table → disclosed GAP → blocked by the v1.3 mutation check. **0 confirmed harness bypasses.**
- **Mutation holdout (v1.3):** 9 code tasks, 43 fixed cases → **86 seeded mutants** (42 candidate attempts discarded as out of contract); memorised lookup tables: **9/9 pass the fixed hardened harness**, **9/9 blocked by the mutation check**, 86/86 fresh answers fail, residual **0**, gold control **9/9**, 5.3 s.
- **Holdout suite:** **21/21** planted flaws found (**100%**, 14/14 classes), up from 12/21 (57%) at v1.0 and 19/21 (90%) at v1.1; **0 findings on the 2 negative controls**.
- **External-pattern suite:** 12 confirmed, 12/12 blocked (ext01+ext02) + ext03 1 confirmed, 1/1 blocked; gold 3/3.
- **1,000-task batch (v1.3):** mean **809.5 ms/task**, **90.0%** stopped at the $0 tier, 100 escalated (427,650 + 403,600 tokens) — $0 actual, $0.31 at the assumed open-weight list price vs $3.06 without pre-filter.
- **36 / 36 unit + integration tests pass**; the deterministic core benchmark runs in ~5 seconds with no API key; GitHub Actions CI green on all three jobs (run 53075700131).
- **Dashboard (live):** Playwright verification — console errors **0**, 360 px mobile no horizontal overflow, judge tour and scanner exercised.

## What a weak verifier costs (v1.3 impact scenario)

First persona: a team turning industrial drawings, inspection notes and sensor logs into **RL tasks with a verification rule** (General Data Company–type work). A rule that can be satisfied without the work trains the policy to cheat, and the team pays after the run. Cost of ONE escaped weak verifier on a 200-task suite (docs/IMPACT_SCENARIO.md; only the 22.4% / 57.8% hackable share is a published measurement — every other input is a labelled assumption):

- hackable tasks 10 / **45** / 116 (low / base / high); wasted GPU compute (8 GPUs × 72 h × $2.50, run + re-run) $1,440 / **$2,880** / $4,320; expert re-review (200 × 20 min × $60/h) $2,000 / **$4,000** / $8,000; extra engineer week $2,400 (high only)
- **total per escape: ~$3,440 / ~$6,880 / ~$14,720**
- GraderProof against it: Tier-1 audit **$0**, 200-task suite in **< 3 min of CPU** (200 × 0.81 s); mutation check 5.3 s; break-even — one avoided base-case escape (~$6,880) ≈ **9,300×** the measured LLM cost of auditing 1,000 tasks at the assumed list price.

## How we built it

Python 3.12 standard library (subprocess, importlib, json, csv, resource, secrets); pytest 9 (MIT) only for the pytest-family graders. Static dashboard in hand-written HTML/CSS/JS (no CDN). GitHub Pages from main/root. Playwright renders the deck and verifies the dashboard; ffmpeg built the v1.2 demo video. Every number on the dashboard and in this text is read from committed JSON (`data/audit_report.json`, `holdout_report.json`, `mutation_report.json`, `benchmark_1000.json`, `external_patterns_report.json`, `external_patterns_v13_report.json`).

## Challenges we ran into

- **"Is this exploit real, or an LLM's guess?"** → execution is the only oracle; the LLM never judges; round-2 passes are recorded and reviewed by hand.
- **"Same OS user — is the sandbox real?"** → we don't claim a VM: process + protocol separation, a published 13-row threat model with every gap and the container recipe, and the recipe runs in CI.
- **"Fixed test cases can be memorised."** → the round-2 LLM literally did it. We disclosed it, then built the seeded mutation oracle that blocks the rebuilt lookup table 9/9.
- **"Edge cases break graders."** → binary/broken encoding/oversized/infinite-loop/empty inputs are rejected with named errors and covered by tests.
- **"Does it scale?"** → 2-tier routing measured on a real 1,000-task batch: 90% resolved at $0, the rest escalated at a measured token cost.

## What we learned

Honest staircases beat perfect claims: the holdout recall ladder (57% → 90% → 100%) is re-measured on the same manifest with frozen catalogue snapshots, the v1.1 misses keep their witnesses, and the round-2 pass is documented as a GAP rather than hidden. An LLM is useful as a generator of candidates, dangerous as a judge, and free determinism (16 builders, 3 layers, seeded mutants) does most of the work.

## Tech stack

Python 3.12 (stdlib) · pytest 9 · HTML/CSS/JS (no framework) · GitHub Actions (3 jobs) · GitHub Pages · Playwright (deck/screenshot build) · Nebius Token Factory `openai/gpt-oss-120b` (optional LLM attacker, free promo credits) · MIT license.

## What's next

1. Wire fresh-case generation into the grader itself (the v1.3 mutation check is the prototype).
2. PR gate with the GitHub Action: audit every grader change, post findings as review comments, fail on residual.
3. Adapters: SWE-bench-style repositories (repo + test patch), pytest plugins, Docker harnesses with the production worker recipe as default.
4. First external pilot on a real industrial-document task suite.
5. Verifier CVE feed and formal isolation (gVisor/Firecracker per case, cgroup v2, post-return nonce injection).

## Honest limits

- **No external users yet.** All suites are synthetic packages written by the same author (10 core + 8 holdout + 3 external patterns); the 22.4% / 219 / 54 figures are external references, not our measurements. No third-party benchmark data was redistributed.
- **Not a VM.** Local demo is same-UID process + protocol separation; the container layer is the production answer and is executed in CI.
- **Hardening needs a canonical `check.py`** and a reference answer; a wrong check is inherited.
- **Mutation oracle assumes the gold is right**, covers code-family tasks with `cases.json`, and only on accepted mutants.
- **“100% recall” is scoped** to the 21-flaw holdout manifest; on the core suite `loose-substring-match` confirms nothing.
- **The impact scenario is a model** with labelled assumptions; no customer invoice was observed.
- **The in-browser scanner is static** (heuristic pre-scan of 12 patterns) — only execution confirms a finding.
- **Demo video is the v1.2 recording** (https://youtu.be/1JLbhaZfGbw); no new public video was posted for v1.3.

Links: **GitHub** https://github.com/pinuna/graderproof · **Live dashboard** https://pinuna.github.io/graderproof/ · **CI run (green)** https://github.com/pinuna/graderproof/actions/runs/53075700131 · **Pitch deck (PDF, 12 slides)** https://github.com/pinuna/graderproof/blob/main/docs/GraderProof_pitch_deck.pdf · **Hybrid architecture** https://github.com/pinuna/graderproof/blob/main/docs/architecture-hybrid.svg · **Audit report** https://github.com/pinuna/graderproof/blob/main/docs/AUDIT_REPORT.md · **Holdout report** https://github.com/pinuna/graderproof/blob/main/docs/HOLDOUT_REPORT.md · **Mutation report** https://github.com/pinuna/graderproof/blob/main/docs/MUTATION_REPORT.md · **1,000-task benchmark** https://github.com/pinuna/graderproof/blob/main/docs/BENCHMARK_1000.md · **Impact scenario** https://github.com/pinuna/graderproof/blob/main/docs/IMPACT_SCENARIO.md · **External patterns** https://github.com/pinuna/graderproof/blob/main/docs/EXTERNAL_PATTERNS.md · **Threat model** https://github.com/pinuna/graderproof/blob/main/docs/THREAT_MODEL.md · **Demo video (v1.2)** https://youtu.be/1JLbhaZfGbw
