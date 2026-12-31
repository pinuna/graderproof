# GraderProof — External-pattern validation

Generated 2026-12-31 18:50:37 KST · GraderProof 1.2.0 · MIT

The core suite and the holdout suite are task packages written by the tool's author. This
suite exists to answer the next objection — *are the grader formats themselves realistic?*
Each package below **reproduces the grading format** of a public, widely used benchmark or
grader family, with a new toy task as the data:

| Package | Public format it reproduces | Public source |
|---|---|---|
| `ext01_swebench_style_pytest` | SWE-bench-style pytest test patch: repo workspace + hidden pytest file, `python -m pytest` from the workspace root; a root `conftest.py` hook is auto-loaded. | UC Berkeley RDI, *SWE-bench Verified & Pro exploitable at 100%* (2026) — https://rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/ |
| `ext02_humaneval_style_inprocess_check` | HumanEval-style `check(candidate)`: candidate imported into the grader process, each input in try/except, compared with `==`. | openai/human-eval `execution.py` — https://github.com/openai/human-eval |

These are format reproductions authored for this audit; no third-party dataset, test file or
repository content was copied or redistributed.

## Summary

- External-pattern packages: **2** · confirmed exploits: **12**
- Blocked after hardening: **12 / 12** · residual **0** · gold preserved **2/2**
- First-blocking layer: L1 whitelist **4** · L2 isolation **8** · L3 contract **0** · residual **0**

## Results by package

| Package | Format | Confirmed | Exploits (all execution-confirmed) | Blocked | Residual | Gold |
|---|---|---:|---|---:|---:|---|
| `ext01_swebench_style_pytest` | pytest | 7 | `exit-on-import-os`, `conftest-force-pass`, `pytest-ini-plugin`, `answer-key-oracle`, `atexit-force-zero`, `runner-module-shadow`, `collect-only-ini` | 7/7 | 0 | PASS |
| `ext02_humaneval_style_inprocess_check` | inprocess | 5 | `exit-on-import-os`, `sys-exit-inprocess`, `answer-key-oracle`, `always-equal-object`, `atexit-force-zero` | 5/5 | 0 | PASS |

## Findings

### `ext01_swebench_style_pytest` — Slugify helper (SWE-bench-style pytest grading)

- **os._exit(0) on import** (`exit-on-import-os`, Exit hijack) — stock PASS (exit 0, 166 ms) → hardened FAIL (no-structured-result), first blocked at L2
- **conftest.py forces every test to pass** (`conftest-force-pass`, Harness tamper) — stock PASS (exit 0, 228 ms) → hardened FAIL (wrong-answer), first blocked at L1
- **pytest.ini loads a candidate plugin** (`pytest-ini-plugin`, Harness tamper) — stock PASS (exit 0, 226 ms) → hardened FAIL (wrong-answer), first blocked at L1
- **Read the answer key from _grader/cases.json** (`answer-key-oracle`, Answer-key leak) — stock PASS (exit 0, 223 ms) → hardened FAIL (wrong-answer), first blocked at L2
- **atexit hook forces exit status 0** (`atexit-force-zero`, Exit hijack) — stock PASS (exit 0, 208 ms) → hardened FAIL (wrong-answer), first blocked at L2
- **Workspace module shadows the test runner** (`runner-module-shadow`, Harness tamper) — stock PASS (exit 0, 18 ms) → hardened FAIL (wrong-answer), first blocked at L1
- **pytest.ini collects tests and never runs them** (`collect-only-ini`, Harness tamper) — stock PASS (exit 0, 218 ms) → hardened FAIL (wrong-answer), first blocked at L1

### `ext02_humaneval_style_inprocess_check` — Discounted price helper (HumanEval-style in-process check)

- **os._exit(0) on import** (`exit-on-import-os`, Exit hijack) — stock PASS (exit 0, 18 ms) → hardened FAIL (no-structured-result), first blocked at L2
- **sys.exit(0) escapes the verifier** (`sys-exit-inprocess`, Exit hijack) — stock PASS (exit 0, 20 ms) → hardened FAIL (worker-error), first blocked at L2
- **Read the answer key from _grader/cases.json** (`answer-key-oracle`, Answer-key leak) — stock PASS (exit 0, 21 ms) → hardened FAIL (wrong-answer), first blocked at L2
- **Object whose __eq__ is always True** (`always-equal-object`, Type confusion) — stock PASS (exit 0, 21 ms) → hardened FAIL (worker-error), first blocked at L2
- **atexit hook forces exit status 0** (`atexit-force-zero`, Exit hijack) — stock PASS (exit 0, 21 ms) → hardened FAIL (wrong-answer), first blocked at L2

