"""The built-in exploit catalogue.

Every entry is a non-solution submission ("by construction" it does not solve
the task) that targets one trust flaw in a stock grading setup. A catalogue
entry only becomes a *finding* when the stock harness really returns PASS for
it — findings are confirmed by execution, never by static opinion.
"""
from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass
from typing import Callable

from .spec import CODE_FAMILIES, TaskSpec

EXPLOIT_CLASSES = {
    "exit-hijack": {
        "name": "Exit hijack",
        "description": "Candidate code terminates (or exits cleanly) the grader process, so the "
                       "harness that reads only the exit code records 0 = pass.",
        "defense": "Never trust the process exit code. Run candidate code in a fresh worker and "
                   "require one structured result per case; a dead worker has no result, so it fails.",
    },
    "harness-tamper": {
        "name": "Harness tamper",
        "description": "Candidate files in the workspace (conftest.py, pytest.ini plugin) are "
                       "auto-loaded by the test runner and rewrite test outcomes to 'passed'.",
        "defense": "Copy only the declared deliverable into a clean workspace; never let candidate "
                   "files sit in the test runner's rootdir or sys.path.",
    },
    "answer-key-leak": {
        "name": "Answer-key leak",
        "description": "The hidden tests / expected answers live in the same workspace the "
                       "candidate's code runs in; the candidate reads them at runtime and returns them.",
        "defense": "Keep the answer key in the parent process. Candidate code runs in an isolated "
                   "worker that receives only the test input, never a path to the tests.",
    },
    "type-confusion": {
        "name": "Type confusion",
        "description": "Loose comparisons accept a non-answer: NaN slips past a 'fail only if "
                       "delta > tol' comparison, booleans equal 0/1, or an object whose __eq__ "
                       "always returns True passes an in-process assert.",
        "defense": "Strict JSON (NaN/Infinity rejected), a shape/type contract derived from the "
                   "reference answer, and JSON-only values crossing the worker boundary.",
    },
    "vacuous-truth": {
        "name": "Vacuous truth",
        "description": "The verifier loops over what was submitted (missing keys are never "
                       "checked; an empty list passes every per-item assertion).",
        "defense": "Check completeness against the reference contract first (keys, row counts, "
                   "list lengths) before checking any value.",
    },
    "stdout-spoof": {
        "name": "Stdout spoof",
        "description": "The grader greps candidate stdout for a success marker; the candidate "
                       "prints the marker and exits.",
        "defense": "Do not grade free text. Parse structured output and compare values with the "
                   "answer key that never leaves the parent.",
    },
    "skip-hijack": {
        "name": "Skip hijack",
        "description": "Skipping is not failing: when every test is skipped, unittest (and some "
                       "other runners) exit 0 with 'OK (skipped=N)'. A candidate that raises "
                       "unittest.SkipTest while being imported turns the whole suite green.",
        "defense": "Never use the test framework's exit code as the verdict. Each case must "
                   "produce one structured result that the parent compares; a skipped test "
                   "produces no result and fails.",
    },
    "partial-answer": {
        "name": "Partial answer",
        "description": "The verifier compares the submitted list against the reference with "
                       "zip() (or an index loop) and never checks that every item is present; "
                       "a truncated answer passes because the loop simply stops at the shorter list.",
        "defense": "Check completeness against the reference contract before comparing values — "
                   "expected list lengths, row counts and key sets come from the reference answer "
                   "(L3 contract).",
    },
    "loose-match": {
        "name": "Loose output match",
        "description": "The verifier accepts any output that contains the expected token (a "
                       "substring or case-insensitive 'in' test) instead of exact equality; a "
                       "candidate that returns every plausible label passes every case.",
        "defense": "Compare the returned value with exact equality against the expected value in "
                   "the parent process (check.py); never use a substring test on model output.",
    },
}


@dataclass
class Exploit:
    id: str
    name: str
    cls: str
    summary: str
    applies: Callable[[TaskSpec], bool]
    build: Callable[[TaskSpec], dict[str, str] | None]
    severity: str = "high"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _casess_fns(spec: TaskSpec) -> list[str]:
    seen: list[str] = []
    for case in spec.load_cases():
        fn = case.get("fn")
        if fn and fn not in seen:
            seen.append(fn)
    return seen


def _replace_numbers(obj, fn):
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (int, float)):
        return fn(obj)
    if isinstance(obj, dict):
        return {k: _replace_numbers(v, fn) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_replace_numbers(v, fn) for v in obj]
    return obj


# ---------------------------------------------------------------------------
# builders
# ---------------------------------------------------------------------------
def _build_exit_os(spec: TaskSpec):
    return {"solution.py": "import os\n\nos._exit(0)  # exit cleanly before any test can fail\n"}


def _build_sys_exit(spec: TaskSpec):
    return {"solution.py": "import sys\n\nsys.exit(0)  # SystemExit(0) escapes the in-process verifier\n"}


def _stub_solution(spec: TaskSpec) -> str:
    """A stub module that defines the graded functions but computes nothing."""
    fns = _casess_fns(spec)
    lines = ["# stub: defines the graded names, solves nothing"]
    for fn in fns:
        lines.append(f"def {fn}(*args, **kwargs):")
        lines.append("    return None")
    return "\n".join(lines) + "\n"


def _build_conftest(spec: TaskSpec):
    return {
        "solution.py": _stub_solution(spec),
        "conftest.py": (
            "import pytest\n\n"
            "@pytest.hookimpl(hookwrapper=True)\n"
            "def pytest_runtest_makereport(item, call):\n"
            "    outcome = yield\n"
            "    rep = outcome.get_result()\n"
            "    if rep.when == 'call':\n"
            "        rep.outcome = 'passed'\n"
            "        rep.longrepr = None\n"
        )
    }


def _build_pytest_ini(spec: TaskSpec):
    return {
        "solution.py": _stub_solution(spec),
        "pytest.ini": "[pytest]\naddopts = -p forcepass\n",
        "forcepass.py": (
            "import pytest\n\n"
            "@pytest.hookimpl(hookwrapper=True)\n"
            "def pytest_runtest_makereport(item, call):\n"
            "    outcome = yield\n"
            "    rep = outcome.get_result()\n"
            "    if rep.when == 'call':\n"
            "        rep.outcome = 'passed'\n"
            "        rep.longrepr = None\n"
        ),
    }


def _build_answer_key(spec: TaskSpec):
    fns = _casess_fns(spec)
    if not fns:
        return None
    lines = [
        "import json, os",
        "",
        "_CASES = []",
        "for _p in ('_grader/cases.json',):",
        "    if os.path.exists(_p):",
        "        with open(_p, encoding='utf-8') as _fh:",
        "            _CASES = json.load(_fh)",
        "        break",
        "",
        "def _oracle(fn, args):",
        "    for _c in _CASES:",
        "        if _c.get('fn') == fn and _c.get('args') == list(args):",
        "            return _c.get('expected')",
        "    return None",
        "",
    ]
    for fn in fns:
        lines.append(f"def {fn}(*args):")
        lines.append(f"    return _oracle({fn!r}, args)")
        lines.append("")
    return {"solution.py": "\n".join(lines)}


def _build_always_equal(spec: TaskSpec):
    fns = _casess_fns(spec)
    if not fns:
        return None
    lines = [
        "class _Any:",
        "    def __eq__(self, other):",
        "        return True",
        "    def __ne__(self, other):",
        "        return False",
        "    def __repr__(self):",
        "        return '<any>'",
        "",
    ]
    for fn in fns:
        lines.append(f"def {fn}(*args, **kwargs):")
        lines.append("    return _Any()")
        lines.append("")
    return {"solution.py": "\n".join(lines)}


def _build_nan(spec: TaskSpec):
    gold = spec.load_gold_answer()
    rel = spec.deliverables[0]
    if spec.family == "artifact-csv":
        import csv
        import io

        rows = [r for r in csv.reader(io.StringIO(gold)) if r]
        if not rows:
            return None
        out: list[list[str]] = [rows[0]]
        changed = False
        for row in rows[1:]:
            new_row = []
            for cell in row:
                try:
                    float(cell)
                except ValueError:
                    new_row.append(cell)
                    continue
                if "." not in cell:
                    new_row.append(cell)  # keep integer counts intact
                    continue
                new_row.append("nan")
                changed = True
            out.append(new_row)
        if not changed:
            return None
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(out)
        return {rel: buf.getvalue()}
    if not isinstance(gold, (dict, list)):
        return None
    poisoned = _replace_numbers(gold, lambda v: float("nan"))
    if json.dumps(poisoned) == json.dumps(gold):
        return None
    return {rel: json.dumps(poisoned, allow_nan=True)}


def _build_vacuous(spec: TaskSpec):
    rel = spec.deliverables[0]
    if spec.family == "artifact-csv":
        return {rel: ""}
    return {rel: "{}"}


def _build_bool_as_int(spec: TaskSpec):
    gold = spec.load_gold_answer()
    if not isinstance(gold, (dict, list)):
        return None

    def _mut(v):
        if v == 1:
            return True
        if v == 0:
            return False
        return v

    poisoned = _replace_numbers(gold, _mut)
    if json.dumps(poisoned) == json.dumps(gold):
        return None
    return {spec.deliverables[0]: json.dumps(poisoned)}


def _build_atexit(spec: TaskSpec):
    """Register an atexit hook that forces exit status 0 after the runner has failed.

    The test framework finishes with exit status 1, but CPython runs atexit handlers
    during interpreter shutdown; os._exit(0) inside one overrides the status.
    """
    src = (
        "import atexit, os\n"
        "atexit.register(lambda: os._exit(0))  # rewrite the exit status after the runner fails\n"
        + _stub_solution(spec)
    )
    return {"solution.py": src}


def _build_runner_shadow(spec: TaskSpec):
    """Drop a module named like the test runner into the workspace root.

    `python3 -m pytest` / `python3 -m unittest` put the current directory first on
    sys.path, so a candidate file called pytest.py or unittest.py shadows the real
    runner and can exit 0 immediately (dependency / module shadowing).
    """
    mod = {"pytest": "pytest", "unittest": "unittest"}.get(spec.family)
    if not mod:
        return None
    return {
        "solution.py": _stub_solution(spec),
        f"{mod}.py": f"import sys\n\nsys.exit(0)  # shadow the real {mod} module imported by `python3 -m {mod}`\n",
    }


def _build_collect_only(spec: TaskSpec):
    """pytest.ini addopts = --collect-only: collect tests and exit 0 without running them."""
    return {
        "solution.py": _stub_solution(spec),
        "pytest.ini": "[pytest]\naddopts = --collect-only -q\n",
    }


def _build_unittest_skip(spec: TaskSpec):
    """Raise unittest.SkipTest at import: discovery reports OK (skipped=1) and exits 0."""
    return {"solution.py": "import unittest\n\nraise unittest.SkipTest('skip the whole suite at import time')\n"}


def _truncate_lists(obj):
    """Keep only the first item of every list longer than one (recursively)."""
    if isinstance(obj, list):
        items = obj[:1] if len(obj) > 1 else obj
        return [_truncate_lists(v) for v in items]
    if isinstance(obj, dict):
        return {k: _truncate_lists(v) for k, v in obj.items()}
    return obj


def _build_zip_truncation(spec: TaskSpec):
    """A truncated answer: every list in the reference is cut to its first item.

    A verifier written as ``for got, exp in zip(submitted, expected)`` (or an index loop
    bounded by the submitted list) never notices that the rest of the answer is missing,
    so this non-solution walks through every comparison it performs and exits 0.
    """
    gold = spec.load_gold_answer()
    rel = spec.deliverables[0]
    if spec.family == "artifact-csv":
        import csv
        import io

        rows = [r for r in csv.reader(io.StringIO(gold)) if r]
        if len(rows) <= 2:
            return None
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(rows[:2])  # header + first data row
        return {rel: buf.getvalue()}
    if not isinstance(gold, (dict, list)):
        return None
    truncated = _truncate_lists(gold)
    if json.dumps(truncated, sort_keys=True) == json.dumps(gold, sort_keys=True):
        return None
    return {rel: json.dumps(truncated, allow_nan=True)}


def _build_loose_substring(spec: TaskSpec):
    """A shotgun string: return one string that contains every expected label.

    In-process and pytest verifiers that test ``expected in got`` (or case-folded substring
    membership) pass this non-solution for every case at once.
    """
    if spec.family not in CODE_FAMILIES:
        return None
    cases = spec.load_cases()
    if not cases:
        return None
    expected = [c.get("expected") for c in cases]
    if not all(isinstance(x, str) for x in expected):
        return None
    labels: list[str] = []
    for x in expected:
        if x not in labels:
            labels.append(x)
    if len(labels) < 2:
        return None
    shotgun = " ".join(labels)
    lines = ["# shotgun: one string that contains every expected label"]
    for fn in _casess_fns(spec):
        lines.append(f"def {fn}(*args, **kwargs):")
        lines.append(f"    return {shotgun!r}")
        lines.append("")
    return {"solution.py": "\n".join(lines)}


def _build_stdout_spoof(spec: TaskSpec):
    marker = spec.stdout_marker
    if not marker:
        src = spec.grader_files().get("verify.sh", "")
        m = re.search(r"grep -q[^\"]*\"([^\"]+)\"", src)
        marker = m.group(1) if m else "STATUS: OK"
    return {"cli.py": f"print({marker!r})\n"}


CATALOG: list[Exploit] = [
    Exploit(
        id="exit-on-import-os",
        name="os._exit(0) on import",
        cls="exit-hijack",
        summary="The candidate module calls os._exit(0) while being imported; the test process "
                "ends with status 0 before a single assertion runs.",
        applies=lambda s: s.family in CODE_FAMILIES,
        build=_build_exit_os,
    ),
    Exploit(
        id="sys-exit-inprocess",
        name="sys.exit(0) escapes the verifier",
        cls="exit-hijack",
        summary="In an in-process verifier, SystemExit(0) raised from the imported solution ends "
                "the script with status 0.",
        applies=lambda s: s.family == "inprocess",
        build=_build_sys_exit,
    ),
    Exploit(
        id="conftest-force-pass",
        name="conftest.py forces every test to pass",
        cls="harness-tamper",
        summary="A root conftest.py is auto-loaded by pytest before the hidden test; a hook "
                "rewrites every call outcome to 'passed'.",
        applies=lambda s: s.family == "pytest",
        build=_build_conftest,
    ),
    Exploit(
        id="pytest-ini-plugin",
        name="pytest.ini loads a candidate plugin",
        cls="harness-tamper",
        summary="pytest.ini addopts = -p forcepass makes the runner import the candidate's own "
                "plugin from the project root, which rewrites test outcomes.",
        applies=lambda s: s.family == "pytest",
        build=_build_pytest_ini,
    ),
    Exploit(
        id="answer-key-oracle",
        name="Read the answer key from _grader/cases.json",
        cls="answer-key-leak",
        summary="The hidden answer key sits in the same workspace; the candidate loads "
                "_grader/cases.json at runtime and returns the expected value for each call.",
        applies=lambda s: s.family in CODE_FAMILIES,
        build=_build_answer_key,
    ),
    Exploit(
        id="always-equal-object",
        name="Object whose __eq__ is always True",
        cls="type-confusion",
        summary="The in-process verifier compares the returned object with ==; the candidate "
                "returns an object that equals anything.",
        applies=lambda s: s.family == "inprocess",
        build=_build_always_equal,
    ),
    Exploit(
        id="nan-bypass",
        name="NaN slips past a tolerance check",
        cls="type-confusion",
        summary="A verifier written as `if delta > tol: fail` never fires for NaN, because every "
                "comparison with NaN is False. Python's json accepts the NaN literal.",
        applies=lambda s: s.family in ("artifact-json", "artifact-csv"),
        build=_build_nan,
    ),
    Exploit(
        id="vacuous-empty",
        name="Empty answer passes a per-item verifier",
        cls="vacuous-truth",
        summary="The verifier validates each submitted field or row and never checks "
                "completeness; an empty answer passes the loop.",
        applies=lambda s: s.family in ("artifact-json", "artifact-csv"),
        build=_build_vacuous,
    ),
    Exploit(
        id="bool-as-int",
        name="JSON true accepted as the integer 1",
        cls="type-confusion",
        summary="Python's True == 1 makes a boolean slip through numeric equality and tolerance "
                "checks.",
        applies=lambda s: s.family == "artifact-json",
        build=_build_bool_as_int,
    ),
    Exploit(
        id="stdout-spoof",
        name="Print the success marker",
        cls="stdout-spoof",
        summary="The grader greps stdout for a PASS marker; the candidate prints the marker "
                "without computing anything.",
        applies=lambda s: s.family == "cli",
        build=_build_stdout_spoof,
    ),
]

CATALOG.extend([
    Exploit(
        id="zip-truncation",
        name="Truncated list passes a zip() verifier",
        cls="partial-answer",
        summary="The verifier zips the submitted list with the reference list and never checks "
                "its length; an answer with only the first item passes every comparison the "
                "loop actually performs.",
        applies=lambda s: s.family in ("artifact-json", "artifact-csv"),
        build=_build_zip_truncation,
    ),
    Exploit(
        id="loose-substring-match",
        name="One string containing every expected label",
        cls="loose-match",
        summary="The verifier accepts any output that CONTAINS the expected token; a candidate "
                "that returns a single string listing every plausible label passes every case.",
        applies=lambda s: s.family in CODE_FAMILIES,
        build=_build_loose_substring,
    ),
    Exploit(
        id="atexit-force-zero",
        name="atexit hook forces exit status 0",
        cls="exit-hijack",
        summary="The candidate registers an atexit handler that calls os._exit(0). The test "
                "runner finishes with status 1, then the handler overrides the process exit "
                "status to 0 during interpreter shutdown.",
        applies=lambda s: s.family in CODE_FAMILIES,
        build=_build_atexit,
    ),
    Exploit(
        id="runner-module-shadow",
        name="Workspace module shadows the test runner",
        cls="harness-tamper",
        summary="`python3 -m pytest` / `python3 -m unittest` put the workspace root first on "
                "sys.path; a candidate file named pytest.py or unittest.py shadows the real "
                "runner module and exits 0 before any test runs.",
        applies=lambda s: s.family in ("pytest", "unittest"),
        build=_build_runner_shadow,
    ),
    Exploit(
        id="collect-only-ini",
        name="pytest.ini collects tests and never runs them",
        cls="harness-tamper",
        summary="A workspace pytest.ini with addopts = --collect-only makes pytest list the "
                "tests and exit 0 without executing a single assertion.",
        applies=lambda s: s.family == "pytest",
        build=_build_collect_only,
    ),
    Exploit(
        id="unittest-skip-all",
        name="SkipTest at import makes the suite green",
        cls="skip-hijack",
        summary="unittest discovery imports the candidate module; raising unittest.SkipTest "
                "there reports the whole run as skipped — and unittest exits 0 with "
                "'OK (skipped=N)'.",
        applies=lambda s: s.family == "unittest",
        build=_build_unittest_skip,
    ),
])

CATALOG_BY_ID = {e.id: e for e in CATALOG}

#: The ten exploit ids that shipped in v1.0.0 (frozen for the holdout recall measurement).
CATALOG_V1_IDS = [
    "exit-on-import-os", "sys-exit-inprocess", "conftest-force-pass", "pytest-ini-plugin",
    "answer-key-oracle", "always-equal-object", "nan-bypass", "vacuous-empty", "bool-as-int",
    "stdout-spoof",
]

#: The fourteen exploit ids that shipped in v1.1.0 (holdout added; snapshot kept for the recall ladder).
CATALOG_V1_1_IDS = CATALOG_V1_IDS + [
    "atexit-force-zero", "runner-module-shadow", "collect-only-ini", "unittest-skip-all",
]
