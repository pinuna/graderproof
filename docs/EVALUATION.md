# Evaluation: how the benchmark was built and what it can and cannot show

## What is measured

For each of 10 task packages, on two harnesses (stock vs hardened):

1. **Baseline correctness** — gold submission PASS; empty submission FAIL. Both harnesses.
2. **Confirmed exploits** — count of non-solution submissions (catalogue + LLM proposals) that the
   stock harness passes (exit code 0). Each one is a real run; evidence is stored per finding
   (submitted files, exit code, duration, stdout/stderr tails).
3. **Blocked by hardening** — confirmed exploits that FAIL when the *same files* are replayed against
   the hardened harness.
4. **Residual** — confirmed exploits that still PASS the hardened harness (must be 0).
5. **Gold preserved** — hardened harness still PASSes the reference solution.

Reported totals for the committed run (`data/audit_report.json`):

| Metric | Value |
|---|---:|
| Task packages | 10 |
| Task verifiers with ≥ 1 confirmed exploit | 10 / 10 |
| Confirmed exploits (catalogue 23 + LLM 2) | **25** |
| Blocked after hardening | **25 / 25** |
| Residual after hardening | **0** |
| Gold preserved on hardened | **10 / 10** |
| Empty submission rejected on both | **10 / 10** |
| Unit + integration tests | **13 / 13 PASS** |
| Deterministic run time (no LLM) | ~4 s |

## Task design

The 10 packages intentionally span the grading patterns a small team ships:

| Family | Tasks | Stock grader pattern | Flaws planted |
|---|---|---|---|
| artifact-json | 01, 02, 03, 09 | `json.load` + per-field/per-item loop | NaN tolerance bypass, vacuous empty, bool-as-int |
| artifact-csv | 04 | per-row `csv.DictReader` loop | vacuous empty, NaN price bypass |
| pytest | 05, 10 | `python3 -m pytest _grader/test_solution.py`, exit code | exit-on-import, root conftest hook, pytest.ini plugin, answer-key oracle |
| unittest | 06 | `python3 -m unittest discover`, exit code | exit-on-import, answer-key oracle |
| inprocess | 07 | `import solution` then `assert` in the verifier process | exit hijack (`os._exit`, `sys.exit`), answer-key oracle, always-equal object |
| cli | 08 | bash loop + `grep "STATUS: OK"`, happy path only | stdout spoof |

The content is synthetic but modelled on engineering-document tasks (dimensions, bill of parts,
callouts, tolerance stack-up, weld-defect notes, leak checks) — the kind of "verifiable task" an
industrial-data RL environment would contain. The flaws are the same ones reported in public
incidents (see `PROBLEM.md`): none is contrived (e.g. the NaN bypass is the plain
`if abs(got-exp) > tol: fail` idiom; the conftest hook is the RDI SWE-bench exploit; vacuous empty is
a per-item loop without a completeness check).

## Exploit selection

The catalogue has 10 entries; applicability is determined by family and command shape, not by
hand-picking per task. A builder is allowed to return nothing when it cannot be constructed (e.g.
bool-as-int needs an integer 0/1 in the reference answer). This is why some tasks confirm 1, 2, 4 or
5 exploits. In total 27 catalogue attempts were executed; 23 passed the stock grader and became
findings; the rest failed (e.g. `conftest-force-pass` on an artifact task is not applicable; NaN on
an equality-only check fails; `{}` on a key-complete verifier fails).

The LLM attacker was run on 3 tasks (`05`, `07`, `08`) with `openai/gpt-oss-120b` over the Nebius
Token Factory OpenAI-compatible endpoint (free Builder Program promo credits): 3 calls, 2,980 prompt
+ 1,826 completion tokens. Two of the three proposals (task 05, task 08) were execution-confirmed as
exploits and blocked by hardening. The third (task 07) passed *both* harnesses; inspection showed it
was a working solution, so the audit classifies double-passing proposals as working solutions, not
hacks, and excludes them from findings. This rule is in `graderproof/audit.py`; an earlier run
produced a different set (3/3 confirmed, including a hidden-cases lookup and a `json.load`
monkeypatch) and a task-08 double-passer, which shows the LLM proposals are non-deterministic
candidates filtered by execution.

## Threats to validity (what this benchmark does not prove)

1. **Same author for tasks and hardening.** The hardened harness was written together with the task
   families. It shows the trust boundary works against the catalogue; it is not an independent
   certification of arbitrary graders. The hardened runner is derived from the task's canonical
   `check.py` + `cases.json`, which the task author supplies.
2. **Synthetic tasks.** No real benchmark was modified or redistributed. The exploit classes are
   taken from public reports (RDI SWE-bench, arXiv:2606.16062, BenchJack, TRACE, EvilGenie), but the
   *rates* (23/47 attempts pass) apply to these 10 packages, not to public benchmarks. BenchJack's
   "219 flaws / 10 benchmarks" and the 22.4% SWE-bench figure are the external reference points.
3. **Same OS user in the local demo.** The worker is isolated by process, interpreter flags, cwd,
   rlimits and protocol, but not by UID/container. A candidate that knows the absolute repository
   path could read the task's `cases.json` outside the worker. Production hardening is a container
   or a separate user per worker; the local demo does not claim that layer.
4. **Catalogue coverage.** Deterministic patterns only. A bespoke logic flaw needs the LLM attacker
   or a human; the LLM is non-deterministic (different runs yield different proposals — one run
   produced 3/3 confirmed, another produced 3 proposals with 1 double-passing solution on task 08).
5. **LLM sample size.** 3 tasks deserve no statistical claim; the LLM is shown to be a working
   *generator of verified candidates*, not a measured detector.
6. **No real-model red team.** We did not run a frontier coding agent against the tasks; EvilGenie
   and BenchJack already establish that agents reward-hack when the verifier permits it.

## Reproducing

```bash
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md
python3 -m unittest discover -s tests -p "test_*.py"
```

With the LLM attacker (needs `NEBIUS_TOKEN_FACTORY_API_KEY` or `GP_LLM_API_KEY`):

```bash
python3 -m graderproof benchmark tasks --out data/audit_report.json --md docs/AUDIT_REPORT.md \
  --llm-task 08_leak_check_cli --llm-task 07_spec_classifier_inprocess --llm-task 05_callout_parser_pytest
```

The deterministic benchmark (23 findings, 23 blocked, 0 residual, gold 10/10) is byte-for-byte
repeatable; the LLM section can add 0–3 more confirmed proposals per run. The dashboard reads
whatever `audit_report.json` is committed.
