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
2. **Audit** — fires a deterministic catalogue of 10 non-solution exploits at the grader, and
   optionally an LLM red-team attacker that reads `task.md` + grader source and proposes up to three
   more.
3. **Confirm by execution** — a candidate becomes a finding only when the stock grader actually
   exits 0 on it. No static guesses, no LLM opinion: the grader is the oracle. Every finding keeps
   the submitted files, exit code, stdout/stderr tail and timing as evidence.
4. **Harden & replay** — derives a hardened harness from the same task package and its canonical
   comparison, replays the same exploit files (all must fail), and re-checks the gold solution (must
   still pass) and the empty submission (must still fail). Survivors are reported as residual.

### Key features

- **10-entry exploit catalogue:** exit hijack (`os._exit(0)` on import, `sys.exit(0)` in-process),
  harness tamper (root `conftest.py` hook, `pytest.ini` `addopts = -p` candidate plugin), answer-key
  oracle (reading `_grader/cases.json`), type confusion (NaN tolerance bypass, JSON `true` as `1`,
  always-equal object), vacuous truth (empty answer passing a per-item loop), stdout spoof.
- **Six grading families:** artifact-JSON, artifact-CSV, pytest, unittest, in-process verifier,
  shell-grep CLI.
- **Execution-only findings:** evidence is a real PASS on the stock grader — zero false positives by
  construction.
- **Generated hardened harness:** deliverable whitelist → strict JSON/shape contract → for code
  tasks a fresh isolated worker per test case (`python3 -I -S`, fresh cwd, `RLIMIT_CPU/AS/FSIZE`,
  stdout discarded) → one JSON value back behind a per-run nonce → comparison in the parent with the
  answer key, which never enters the candidate's process.
- **Optional LLM attacker:** any OpenAI-compatible endpoint (we used Nebius Token Factory's
  `openai/gpt-oss-120b` on free Builder Program promo credits, 3 calls, ~4.8k tokens). Proposals
  are just more candidate submissions; a proposal that passes both harnesses is classified as a
  working solution, not a hack.
- **Static dashboard (GitHub Pages):** every finding with its submitted code, stock verdict and
  hardened verdict; benchmark table; catalogue; defences; limitations. No trackers, no external
  fonts or scripts.

### Results (committed run)

- **10 task packages**, all 10 stock verifiers vulnerable: **25 confirmed exploits**
  (23 catalogue + 2 LLM-proposed).
- **25 / 25 blocked** after hardening; **0 residual**.
- **10 / 10 gold solutions still pass**; 10 / 10 empty submissions still fail.
- **13 / 13 unit + integration tests pass**; deterministic benchmark runs in ~4 seconds with no API
  key (Python standard library; pytest only for the pytest-family tasks).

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
`hardened_grade`; `worker.py` is the isolated per-case worker; `catalog.py` builds the 10 exploit
submissions; `llm_attacker.py` queries an OpenAI-compatible endpoint; `audit.py` orchestrates and
builds the report; `cli.py` exposes `list / tasks / audit / harden / benchmark`. The dashboard
renders `data/audit_report.json`, which is the direct output of the benchmark command.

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
- **Keeping the demo honest.** The local demo runs parent and worker under one OS user; the
  dashboard and README state that production deployments add a container/user per worker as the
  outer layer, instead of overclaiming.

### What's next

- **GitHub Action:** audit every grader change in a PR, post findings as review comments, fail the
  check on residual exploits.
- **Adapters:** SWE-bench-style repositories (repo + test patch as the unit), pytest plugins,
  Docker-based harnesses.
- **Verifier CVE feed:** the confirmed patterns as a versioned checklist for RL-environment builders.
- **Iterative attacker:** feed blocked attempts back to the LLM attacker to look for bypasses of the
  hardened harness itself, then harden again.

### Testing instructions

```bash
git clone https://github.com/pinuna/graderproof && cd graderproof
python3 -m graderproof list
python3 -m graderproof audit tasks/05_callout_parser_pytest
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
python3 -m unittest discover -s tests -p "test_*.py"
```

For the pytest-family tasks install pytest (`pip install --user pytest`). The optional LLM attacker
needs `NEBIUS_TOKEN_FACTORY_API_KEY` (or `GP_LLM_API_KEY`) and `--llm`; it is not required for any of
the 23 deterministic findings.

### Team

Solo entry — `pinuna` (GitHub).

### Acknowledgements

pytest (MIT); public research cited above; Nebius Token Factory free Builder Program credits for the
optional LLM attacker. All task data, code and text are original work.
