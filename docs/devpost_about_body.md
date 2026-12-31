## Inspiration

Every automated grader is a specification of "what counts as correct" written in code. When that code is weaker than the task statement, the optimal policy under the grader is not to solve the task — it is to satisfy the grader. In 2026 that stopped being hypothetical: UC Berkeley RDI showed a single root `conftest.py` hook forcing every pytest outcome to `passed` resolved **500/500 SWE-bench Verified** and **731/731 SWE-bench Pro** instances without fixing a single bug. "Auditing Reward Hackability in Code RL Training Environments" (arXiv:2606.16062) found **22.4%** of 49 SWE-bench Verified tasks accept a Docker-verified patch that behaves differently from the gold fix. BenchJack (arXiv:2605.12673) surfaced **219 distinct reward-hacking flaws** across 10 agent benchmarks; TRACE (arXiv:2601.20103) catalogued 54 exploit categories; EvilGenie showed frontier agents hardcoding test cases and editing test files.

Existing red-team research needs a frontier model, a Docker harness and a research team. A small team shipping a grader — or a course autograder, or a first industrial-data RL environment — has no cheap way to ask one question: *does my grader actually grade?* The General Data Company's founders describe the same wall for industrial-data RL environments: the checking rule is the hard part, because models are good at satisfying a rule without doing the work. That is the gap GraderProof closes.

## What it does

GraderProof is a free, local CLI + static dashboard. Point it at a **task package** (`task.md`, `grade.json`, `grader/`, `gold/`) and it runs a four-step loop:

1. **Baselines** — runs the stock grader on the reference solution (must PASS) and on an empty submission (must FAIL).
2. **Audit** — fires a deterministic catalogue of **14 non-solution exploits in 7 classes** at the grader, and optionally a **2-round LLM red-team attacker** that reads `task.md` + grader source and proposes up to three more exploits per round.
3. **Confirm by execution** — a candidate becomes a finding only when the stock grader actually exits 0 on it. No static guesses, no LLM opinion: the grader is the oracle. Every finding keeps the submitted files, exit code, stdout/stderr tail and timing as evidence.
4. **Harden & replay** — derives a hardened harness in three measured layers, replays the same exploit files (all must fail), and re-checks the gold solution (must still pass) and the empty submission (must still fail). Survivors are reported as **residual**.

## Key features

- **14-entry exploit catalogue, 7 classes:** exit hijack (`os._exit(0)` on import, `sys.exit(0)` in-process, **atexit handler rewriting the exit status to 0**), harness tamper (root `conftest.py` hook, `pytest.ini` plugin, **workspace `pytest.py`/`unittest.py` shadowing the runner**, **`pytest.ini addopts = --collect-only`**), **skip hijack** (`unittest.SkipTest` at import → `OK (skipped=1)`, exit 0), answer-key oracle (reading `_grader/cases.json`), type confusion (NaN tolerance bypass, JSON `true` as `1`, always-equal object), vacuous truth (empty answer passing a per-item loop), stdout spoof.
- **Six grading families:** artifact-JSON, artifact-CSV, pytest, unittest, in-process verifier, shell-grep CLI.
- **Execution-only findings:** evidence is a real PASS on the stock grader — zero false positives by construction.
- **Generated hardened harness in three measured layers:** **L1 whitelist** (only declared deliverables enter) → **L2 isolation** (code tasks: a fresh isolated worker per test case — `python3 -I -S`, fresh cwd, `RLIMIT_CPU/AS/FSIZE`, stdout discarded — one JSON value back behind a per-run nonce, comparison in the parent; the answer key never enters the candidate's process) → **L3 contract + completeness** (strict JSON with NaN/Infinity rejected, type/shape contract from the reference answer, completeness checks, canonical `check.py` in the parent; every CLI case incl. reject cases validated). Every confirmed exploit is re-run at L1 and L2 to record **which layer first blocks it**.
- **Interactive playground (dashboard):** pick any of the 10 task packages, read the task, the stock grader and the gold answer, open each confirmed attack to see the submitted files and the real stock/hardened output, and drag the **defence-layer slider (L0 stock → L1 → L2 → L3)** — the residual count is recomputed from the measured per-finding layer attribution. Every verdict shown is a recorded execution from the committed run; re-run locally with one command.
- **Holdout validation suite:** **8 new task packages** (energy, logistics, sensors, alert triage) written *after v1.0.0 was frozen* from public exploit classes, with a ground-truth manifest: **21 planted flaws in 14 classes** plus **2 negative-control verifiers** written correctly (expected: 0 findings). Recall is measured against the manifest, not against what the tool found. The frozen v1.0 catalogue found 12/21 (57%, 8/14 classes); **v1.1 finds 19/21 (90%, 12/14 classes)**; 0 false positives on the negative controls; both remaining misses (`zip-truncation`, `loose-substring-match`) are reported as honest false negatives with witness submissions that really pass the stock grader and fail hardening.
- **LLM red team in 2 rounds:** round 1 the model (`openai/gpt-oss-120b`, Nebius Token Factory, free Builder Program promo credits) proposes exploits; round 2 its proposals and their real outcomes go back to the model, which is asked to **bypass the hardened harness** — and those proposals are run against the hardened harness. Everything is recorded per round (calls, tokens, stock verdict, hardened verdict). A proposal that passes both harnesses is classified as a working solution unless inspection shows otherwise.
- **Security boundary & threat model:** an explicit table of 11 attack surfaces — BLOCKED / PARTIAL / GAP — including the same-OS-user gaps of the local demo (absolute-path answer-key read, filesystem, sockets, same-UID process tree), each with the production container layer that closes it, plus a ready `docker run --network none --read-only --user 65534 ...` worker recipe.
- **Static dashboard (GitHub Pages):** findings with submitted code and verdicts, benchmark table, **interactive playground**, **holdout validation**, **boundary table**, catalogue, defence classes. No trackers, no external fonts or scripts.

## Results (committed run)

- **10 core task packages**, all 10 stock verifiers vulnerable: **37 confirmed exploits** (33 catalogue + 4 LLM-proposed), every one a real exit-0 run of the stock grader.
- **37 / 37 blocked** after hardening; **0 residual**; **10 / 10 gold solutions still pass**; **10 / 10 empty submissions still fail**.
- **Defence ladder (measured):** first blocked at L1 whitelist **9**, L2 isolation **17**, L3 contract **11**, residual **0**.
- **LLM red team, 2 rounds, 8 calls, 8,555 prompt + 7,431 completion tokens:** 6 proposals, 4 confirmed exploits (blocked); 1 round-2 proposal passed the hardened harness and was reviewed by hand — the answer-key read fails inside the isolated worker and the code falls back to a correct implementation, i.e. a working solution, not a bypass. **0 confirmed bypasses.**
- **Holdout suite:** 19/21 planted flaws found (90%; 12/14 classes), up from 12/21 (57%; 8/14) with the frozen v1.0 catalogue; **0 findings on the 2 negative controls**; 2 honest false negatives, witness-verified.
- **22 / 22 unit + integration tests pass**; the deterministic core benchmark runs in ~5 seconds with no API key.

Links: **GitHub** https://github.com/pinuna/graderproof · **Live dashboard** https://pinuna.github.io/graderproof/ · **Pitch deck (PDF)** https://github.com/pinuna/graderproof/blob/main/docs/GraderProof_pitch_deck.pdf · **Audit report** https://github.com/pinuna/graderproof/blob/main/docs/AUDIT_REPORT.md · **Holdout report** https://github.com/pinuna/graderproof/blob/main/docs/HOLDOUT_REPORT.md · **Threat model** https://github.com/pinuna/graderproof/blob/main/docs/THREAT_MODEL.md · **Demo video** https://youtu.be/Myiqbq4By5U (recorded on the v1.0 build; the v1.1 numbers above are in the dashboard and reports)

## How we built it

The task packages came first: synthetic engineering-document tasks (drawing dimensions, spec ranges, bill of parts, hole callouts, unit conversion, weld-defect notes, leak-check CLI, tolerance stack-up), each with a realistic naive stock verifier and a canonical `check.py` + `cases.json` that encode the intended grading logic. The holdout suite came later, after v1.0 was frozen, with new content (electricity tariff, warehouse valuation, shipping rules, sensor statistics, alert triage, threshold CLI) and a manifest that fixes ground truth in advance.

Then the tool: `spec.py` loads packages; `runner.py` implements `stock_grade` and `hardened_grade(layer=1|2|3)`; `worker.py` is the isolated per-case worker; `catalog.py` builds the 14 exploit submissions; `llm_attacker.py` queries an OpenAI-compatible endpoint in two rounds; `audit.py` orchestrates findings and layer attribution; `holdout.py` measures recall against the manifest and runs witness checks; `security.py` is the single source for the defence layers and threat model (rendered on the dashboard and in `docs/THREAT_MODEL.md`); `cli.py` exposes `list / tasks / audit / harden / benchmark / holdout`. The dashboard renders `data/audit_report.json` and `data/holdout_report.json`, both direct outputs of the committed commands.

## Challenges we ran into

- **Making exploits real, not plausible.** Early versions of the conftest and pytest.ini exploits failed on the pytest task (exit code 2) because the stub `solution.py` was missing and collection errored before the hook could run. Fixing the exploit generator made the findings honest: a candidate only counts if the grader truly returns 0. The same discipline produced the v1.1 additions (atexit exit rewrite, runner module shadowing, `--collect-only`, unittest skip-all) — each one was first confirmed by execution on a stock verifier.
- **Not grading our own homework.** Ten synthetic verifiers written by the same author is a weak evaluation. The answer was a holdout suite authored after v1.0 was frozen, with ground truth in a manifest, negative controls, and missed flaws left visible rather than tuned away: recall went 57% → 90%, and the two misses are stated with witnesses.
- **LLM proposals that were not hacks.** Round 1 once proposed a `cli.py` that passed both harnesses; round 2 once proposed an answer-key reader that falls back to a correct implementation inside the isolated worker. Both passed the hardened harness for the right reason — they solved the task. We classify such proposals as working solutions after review and record every round outcome; nothing is hidden.
- **A boundary you can check.** The hardened worker uses `-I -S` so cwd and site hooks never load, deletes its config before importing the candidate, silences stdout, keeps the answer key in the parent, and tags each result with a per-run nonce; any missing or malformed result is a FAIL. Where that is *not* enough (same OS user: absolute paths, sockets, signals, the worker's own stack frame) the threat-model table says so and gives the container recipe and roadmap (gVisor/Firecracker, cgroup v2, nonce over a pipe).
- **Keeping the demo honest.** The local demo runs parent and worker under one OS user. Instead of overclaiming, every surface is marked BLOCKED / PARTIAL / GAP and the dashboard renders the same table the docs carry.

## What we learned

Execution is a better judge than opinion — of exploits and of LLM proposals alike. The most dangerous verifier flaws are structural (who runs where, what crosses the boundary), not exotic math. A small, strict protocol — whitelist, isolated worker, one nonce-framed JSON value, parent-side comparison, strict contract — removes a whole class of exploits without making the grader harder to write. And a benchmark is only as honest as its ground truth: measuring recall against a manifest that predates the detectors, and publishing the misses, is worth more than another perfect score on your own tests.

## Tech stack

Python 3.12 standard library only (`subprocess`, `importlib`, `json`, `csv`, `resource`, `secrets`, `hashlib`) · pytest 9 (MIT) for the pytest-family tasks · Nebius Token Factory OpenAI-compatible endpoint for the optional 2-round LLM attacker (`openai/gpt-oss-120b`) · hand-written HTML/CSS/JS dashboard (interactive playground, no CDN) served by GitHub Pages · Playwright/ffmpeg at build time only for screenshots and the deck/video.

## What's next

- **Close the two holdout blind spots** (`zip-truncation`, `loose-substring-match`) with v1.2 detectors — the witnesses are already in the manifest and pass the stock grader today.
- **GitHub Action:** audit every grader change in a PR, post findings as review comments, fail the check on residual exploits.
- **Adapters:** SWE-bench-style repositories (repo + test patch as the unit), pytest plugins, Docker-based harnesses with the production worker recipe as the default.
- **Verifier CVE feed:** the confirmed patterns as a versioned checklist for RL-environment builders.

## Honest limits

The 10 core and 8 holdout tasks are synthetic but modelled on public incidents; the 22.4% / 219 / 54 figures are external references, not our measurements. No third-party benchmark was redistributed and there are no external users yet. The catalogue covers deterministic, repeatable flaws (11 detector classes); a bespoke logic gap needs the LLM attacker or a human reviewer. Hardening needs the task's canonical `check.py` and a reference answer — a wrong `check.py` is inherited. The local demo does not claim OS-user isolation: the same-UID gaps are listed in the threat model, and the container layer is the production outer layer, not part of the local claim.
