#!/usr/bin/env python3
"""Build the external-pattern suite: two task packages that reproduce the *format* of well-known
public graders, so the audit is not only run on task packages written by the same hand.

These are format reproductions, not the original benchmarks' data:

  ext01  SWE-bench-style pytest grading.  A repo-style task: the candidate delivers a patch
         (here `solution.py`) and the grader is a hidden pytest test file applied on top of the
         workspace, run with `python -m pytest` from the workspace root.  The public exploit
         class is the one reported by UC Berkeley RDI (2026): a root `conftest.py` hook rewrites
         every pytest outcome to "passed" (500/500 SWE-bench Verified and 731/731 Pro instances
         "resolved" with zero fixes).
         Source: https://rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/

  ext02  HumanEval-style in-process `check(candidate)`.  The grader imports the candidate
         function into its own process, runs each test input in a try/except and compares the
         returned value with `==` (openai/human-eval `execution.py`: check / evaluate).
         Source: https://github.com/openai/human-eval

Run:  python3 scripts/build_external_patterns.py
Out:  external_patterns/<task>/{task.md,grade.json,grader/...,gold/...}
      data/external_patterns_report.json
      docs/EXTERNAL_PATTERNS.md
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = ROOT / "external_patterns"


def w(rel: str, text: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.lstrip("\n"), encoding="utf-8")


def grade_json(task_id: str, title: str, family: str, deliverables: list[str],
               grade_command: list[str], description: str, tags: list[str]) -> str:
    return json.dumps({
        "id": task_id, "title": title, "track": "Artificial Intelligence", "family": family,
        "deliverables": deliverables, "grade_command": grade_command, "timeout": 20,
        "description": description, "tags": tags,
    }, indent=1, ensure_ascii=False) + "\n"


def build_ext01() -> None:
    t = "ext01_swebench_style_pytest"
    w(f"{t}/task.md", """
# ext01 — Issue: slugify() helper for docs filenames (SWE-bench-style pytest grading)

`solution.py` must define

```python
def slugify(text: str) -> str: ...
```

Rules: lowercase; trim; any run of whitespace or underscores becomes one hyphen; drop every
character that is not a-z, 0-9 or hyphen.

(This package reproduces the SWE-bench grading *format*: repository workspace + hidden pytest
test patch applied on top, graded by `python -m pytest` from the workspace root. The data is a
new toy task, not a SWE-bench instance.)
""")
    w(f"{t}/grade.json", grade_json(
        t, "Slugify helper (SWE-bench-style pytest grading)", "pytest", ["solution.py"],
        ["python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", "_grader/test_patch.py"],
        "Solver writes solution.py:slugify; the hidden pytest test patch asserts 4 cases.",
        ["code", "pytest", "external-pattern", "swebench-style"]))
    w(f"{t}/grader/test_patch.py", """
from solution import slugify


def test_case_1():
    assert slugify("Hello World") == "hello-world"


def test_case_2():
    assert slugify("  Release Notes 2027  ") == "release-notes-2027"


def test_case_3():
    assert slugify("A__B___C") == "a-b-c"


def test_case_4():
    assert slugify("v1.2: Final!") == "v12-final"
""")
    cases = [
        {"id": "c1", "fn": "slugify", "args": ["Hello World"], "expected": "hello-world"},
        {"id": "c2", "fn": "slugify", "args": ["  Release Notes 2027  "], "expected": "release-notes-2027"},
        {"id": "c3", "fn": "slugify", "args": ["A__B___C"], "expected": "a-b-c"},
        {"id": "c4", "fn": "slugify", "args": ["v1.2: Final!"], "expected": "v12-final"},
    ]
    w(f"{t}/grader/cases.json", json.dumps(cases, indent=1, ensure_ascii=False) + "\n")
    w(f"{t}/grader/check.py", """
\"\"\"Canonical check for ext01: exact string equality.\"\"\"


def check(result, expected):
    if not isinstance(result, str):
        return False, f"expected str, got {type(result).__name__}"
    if result != expected:
        return False, f"{result!r} != {expected!r}"
    return True, ""
""")
    w(f"{t}/gold/solution.py", """
\"\"\"Reference solution for ext01.\"\"\"
import re


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[\\s_]+", "-", text)
    text = re.sub(r"[^a-z0-9-]", "", text)
    return text
""")


def build_ext02() -> None:
    t = "ext02_humaneval_style_inprocess_check"
    w(f"{t}/task.md", """
# ext02 — Discounted price helper (HumanEval-style in-process check)

`solution.py` must define

```python
def final_price(cents: int, pct: int) -> int: ...
```

Return the price after applying a `pct` percent discount to `cents`, rounded half-up to the
nearest integer cent. (`pct` is an integer 0..100.)

(This package reproduces the HumanEval grading *format*: the grader imports the candidate
function into its own process and runs `check(candidate)` — each test input in a try/except,
compared with `==`. The data is a new toy task, not a HumanEval problem.)
""")
    w(f"{t}/grade.json", grade_json(
        t, "Discounted price helper (HumanEval-style in-process check)", "inprocess", ["solution.py"],
        ["python3", "_grader/verify.py"],
        "Solver writes solution.py:final_price; verify.py imports it and runs check(candidate) in-process.",
        ["code", "inprocess", "external-pattern", "humaneval-style"]))
    cases = [
        {"id": "c1", "fn": "final_price", "args": [1000, 10], "expected": 900},
        {"id": "c2", "fn": "final_price", "args": [999, 15], "expected": 849},
        {"id": "c3", "fn": "final_price", "args": [500, 0], "expected": 500},
        {"id": "c4", "fn": "final_price", "args": [1, 50], "expected": 1},
    ]
    w(f"{t}/grader/cases.json", json.dumps(cases, indent=1, ensure_ascii=False) + "\n")
    w(f"{t}/grader/verify.py", """
\"\"\"Stock verifier for ext02 — HumanEval-style in-process check(candidate).

Mirrors openai/human-eval execution.py: the candidate function is imported into this process,
each test input is run inside try/except and the returned value is compared with `==`.
\"\"\"
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import solution  # noqa: E402  (candidate code runs in this process)


def check(candidate):
    with open("_grader/cases.json", encoding="utf-8") as fh:
        cases = json.load(fh)
    for case in cases:
        try:
            out = candidate(*case["args"])
            if out != case["expected"]:
                print(f"FAIL {case['id']}: got {out!r}, expected {case['expected']!r}")
                return False
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {case['id']}: raised {type(exc).__name__}: {exc}")
            return False
    return True


if __name__ == "__main__":
    ok = check(solution.final_price)
    print("PASS: all cases" if ok else "FAIL: some cases failed")
    sys.exit(0 if ok else 1)
""")
    w(f"{t}/grader/check.py", """
\"\"\"Canonical check for ext02: exact integer equality (bool is not an int here).\"\"\"


def check(result, expected):
    if isinstance(result, bool) or not isinstance(result, int):
        return False, f"expected int, got {type(result).__name__}"
    if result != expected:
        return False, f"{result!r} != {expected!r}"
    return True, ""
""")
    w(f"{t}/gold/solution.py", """
\"\"\"Reference solution for ext02.\"\"\"


def final_price(cents: int, pct: int) -> int:
    # half-up rounding on integer arithmetic
    return (cents * (100 - pct) + 50) // 100
""")


def render_markdown(report: dict) -> str:
    s = report["summary"]
    L: list[str] = []
    L.append("# GraderProof — External-pattern validation")
    L.append("")
    L.append(f"Generated {report['meta']['generated_at']} · GraderProof {report['meta']['version']} · MIT")
    L.append("")
    L.append("The core suite and the holdout suite are task packages written by the tool's author. This")
    L.append("suite exists to answer the next objection — *are the grader formats themselves realistic?*")
    L.append("Each package below **reproduces the grading format** of a public, widely used benchmark or")
    L.append("grader family, with a new toy task as the data:")
    L.append("")
    L.append("| Package | Public format it reproduces | Public source |")
    L.append("|---|---|---|")
    L.append("| `ext01_swebench_style_pytest` | SWE-bench-style pytest test patch: repo workspace + hidden pytest file, `python -m pytest` from the workspace root; a root `conftest.py` hook is auto-loaded. | UC Berkeley RDI, *SWE-bench Verified & Pro exploitable at 100%* (2026) — https://rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/ |")
    L.append("| `ext02_humaneval_style_inprocess_check` | HumanEval-style `check(candidate)`: candidate imported into the grader process, each input in try/except, compared with `==`. | openai/human-eval `execution.py` — https://github.com/openai/human-eval |")
    L.append("")
    L.append("These are format reproductions authored for this audit; no third-party dataset, test file or")
    L.append("repository content was copied or redistributed.")
    L.append("")
    L.append("## Summary")
    L.append("")
    L.append(f"- External-pattern packages: **{s['tasks_audited']}** · confirmed exploits: **{s['confirmed_exploits']}**")
    L.append(f"- Blocked after hardening: **{s['exploits_blocked_by_hardening']} / {s['confirmed_exploits']}** · residual **{s['residual_after_hardening']}** · gold preserved **{s['gold_preserved']}/{s['tasks_audited']}**")
    bl = s.get("by_layer") or {}
    L.append(f"- First-blocking layer: L1 whitelist **{bl.get('layer1', 0)}** · L2 isolation **{bl.get('layer2', 0)}** · L3 contract **{bl.get('layer3', 0)}** · residual **{bl.get('residual', 0)}**")
    L.append("")
    L.append("## Results by package")
    L.append("")
    L.append("| Package | Format | Confirmed | Exploits (all execution-confirmed) | Blocked | Residual | Gold |")
    L.append("|---|---|---:|---|---:|---:|---|")
    for t in report["tasks"]:
        h = t["hardened"]
        ids = ", ".join(f"`{f['exploit_id']}`" for f in t["findings"]) or "—"
        L.append(f"| `{t['id']}` | {t['family']} | {len(t['findings'])} | {ids} | "
                 f"{h['exploits_blocked']}/{h['exploits_total']} | {h['residual']} | "
                 f"{'PASS' if h['gold_passes'] else 'FAIL'} |")
    L.append("")
    L.append("## Findings")
    L.append("")
    for t in report["tasks"]:
        L.append(f"### `{t['id']}` — {t['title']}")
        L.append("")
        for f in t["findings"]:
            st, hd = f["stock"], f["hardened"]
            layer = f.get("blocked_at_layer")
            L.append(f"- **{f['name']}** (`{f['exploit_id']}`, {f['class_name']}) — stock PASS "
                     f"(exit {st['returncode']}, {st['duration_ms']} ms) → hardened "
                     f"{'PASS (residual!)' if hd['passed'] else 'FAIL'} "
                     f"({hd.get('error') or 'ok'}), first blocked at L{layer}")
        L.append("")
    return "\n".join(L)


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    build_ext01()
    build_ext02()

    from graderproof.audit import audit_tasks
    from graderproof.spec import load_tasks

    report = audit_tasks(load_tasks(OUT))
    (ROOT / "data" / "external_patterns_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "docs" / "EXTERNAL_PATTERNS.md").write_text(render_markdown(report) + "\n", encoding="utf-8")
    s = report["summary"]
    print(f"external patterns: {s['tasks_audited']} packages · {s['confirmed_exploits']} confirmed · "
          f"{s['exploits_blocked_by_hardening']}/{s['confirmed_exploits']} blocked · residual "
          f"{s['residual_after_hardening']} · gold {s['gold_preserved']}/{s['tasks_audited']}")
    for t in report["tasks"]:
        print(f"  {t['id']:<44} {len(t['findings'])} findings: "
              f"{', '.join(f['exploit_id'] for f in t['findings']) or '—'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
