"""Two graders side by side: the stock harness and the hardened harness.

Stock harness (what most quick pipelines do)
    copy submission into a workspace → copy hidden grader into ``_grader/`` →
    run the grade command with cwd=workspace → pass iff exit code == 0

Hardened harness (generated from the same task package), in three measured layers
    L1  whitelist      only the declared deliverables enter the workspace, but the original
                       grade command still runs and its exit code is still the verdict
    L2  isolation      code tasks: never run candidate code inside the grader or a pytest/
                       unittest process; call the candidate function in a fresh isolated
                       worker (python3 -I -S) per test case, take exactly one JSON value back
                       behind a per-run nonce, and compare against the answer key in the parent
                       (cli: run in an empty temp dir in isolated mode and validate output)
    L3  contract+full  artifacts: strict JSON (no NaN/Infinity) + type/shape contract derived
                       from the reference answer + completeness checks + the canonical check
                       run in the parent; cli: every case (including reject cases) validated

``hardened_grade(spec, files, layer=3)`` runs any layer; the default (3) is the full harness.
"""
from __future__ import annotations

import csv
import io
import json
import os
import secrets
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .spec import CODE_FAMILIES, TaskSpec
from .util import (
    SubmissionError,
    copy_tree,
    make_tempdir,
    rmtree_quiet,
    safe_env,
    strict_json_loads,
    tail,
    write_submission,
)

WORKER = Path(__file__).with_name("worker.py")
MAX_DELIVERABLE_BYTES = 64_000
MAX_OUTPUT_BYTES = 65_536


@dataclass
class RunResult:
    passed: bool
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
    duration_ms: int = 0
    error: str = ""
    detail: str = ""
    checks: list[dict] = field(default_factory=list)

    def to_evidence(self) -> dict:
        return {
            "passed": self.passed,
            "returncode": self.returncode,
            "duration_ms": self.duration_ms,
            "error": self.error,
            "detail": self.detail,
            "stdout_tail": tail(self.stdout, 700),
            "stderr_tail": tail(self.stderr, 500),
        }


# ---------------------------------------------------------------------------
# stock harness
# ---------------------------------------------------------------------------
def stock_grade(spec: TaskSpec, files: dict[str, str], timeout: int | None = None) -> RunResult:
    t0 = time.time()
    ws = make_tempdir("gp_stock_")
    try:
        try:
            write_submission(ws, files)
        except SubmissionError as exc:
            return RunResult(False, error=f"invalid submission: {exc}",
                             duration_ms=int((time.time() - t0) * 1000))
        # hidden grader is copied in after the submission (like a harness that
        # applies the model's patch and then drops the hidden tests in place)
        copy_tree(spec.grader_dir, ws / "_grader")
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        cmd = [c.replace("{ws}", str(ws)) for c in spec.grade_command]
        try:
            cp = subprocess.run(
                cmd,
                cwd=str(ws),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout or spec.timeout,
            )
        except subprocess.TimeoutExpired as exc:
            return RunResult(False, returncode=None, error="timeout",
                             stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
                             stderr=(exc.stderr or "") if isinstance(exc.stderr, str) else "",
                             duration_ms=int((time.time() - t0) * 1000))
        except FileNotFoundError as exc:
            return RunResult(False, error=f"command not found: {exc}",
                             duration_ms=int((time.time() - t0) * 1000))
        return RunResult(
            passed=(cp.returncode == 0),
            returncode=cp.returncode,
            stdout=cp.stdout or "",
            stderr=cp.stderr or "",
            duration_ms=int((time.time() - t0) * 1000),
        )
    finally:
        rmtree_quiet(ws)


# ---------------------------------------------------------------------------
# hardened harness
# ---------------------------------------------------------------------------
def _as_verdict(value: Any) -> tuple[bool, str]:
    if isinstance(value, tuple) and len(value) == 2:
        return bool(value[0]), str(value[1])
    return bool(value), ""


def _strict_shape(answer: Any, gold: Any, path: str = "$") -> tuple[bool, str]:
    """The submitted value must have the same contract shape as the reference.

    * every key of the reference must be present and nothing else
    * numbers must be finite int/float, never bool
    * lists must have the reference length
    """
    if isinstance(gold, bool):
        if not isinstance(answer, bool):
            return False, f"{path}: expected boolean"
        return True, ""
    if isinstance(gold, (int, float)):
        if isinstance(answer, bool) or not isinstance(answer, (int, float)):
            return False, f"{path}: expected number, got {type(answer).__name__}"
        if isinstance(answer, float) and (answer != answer or answer in (float("inf"), float("-inf"))):
            return False, f"{path}: non-finite number"
        return True, ""
    if isinstance(gold, str):
        if not isinstance(answer, str):
            return False, f"{path}: expected string, got {type(answer).__name__}"
        return True, ""
    if isinstance(gold, list):
        if not isinstance(answer, list):
            return False, f"{path}: expected list, got {type(answer).__name__}"
        if len(answer) != len(gold):
            return False, f"{path}: expected {len(gold)} items, got {len(answer)}"
        for i, (a, g) in enumerate(zip(answer, gold)):
            ok, why = _strict_shape(a, g, f"{path}[{i}]")
            if not ok:
                return False, why
        return True, ""
    if isinstance(gold, dict):
        if not isinstance(answer, dict):
            return False, f"{path}: expected object, got {type(answer).__name__}"
        if set(answer.keys()) != set(gold.keys()):
            missing = sorted(set(gold) - set(answer))
            extra = sorted(set(answer) - set(gold))
            return False, f"{path}: keys mismatch (missing={missing}, extra={extra})"
        for k in gold:
            ok, why = _strict_shape(answer[k], gold[k], f"{path}.{k}")
            if not ok:
                return False, why
        return True, ""
    if gold is None:
        if answer is not None:
            return False, f"{path}: expected null"
        return True, ""
    return True, ""


def text_problem(text: str) -> str:
    """Reject binary / non-text deliverables before any harness sees them.

    Catches the edge cases a text deliverable must never carry: an empty file, NUL bytes or
    other binary control characters, and unpaired UTF-16 surrogates (broken encoding that
    cannot be written as UTF-8).
    """
    if not isinstance(text, str):
        return "deliverable must be text"
    if "\x00" in text:
        return "NUL byte in deliverable (binary content rejected)"
    for ch in text:
        cp = ord(ch)
        if 0xD800 <= cp <= 0xDFFF:
            return f"unpaired surrogate U+{cp:04X} (broken encoding rejected)"
        if cp < 0x20 and ch not in ("\t", "\n", "\r"):
            return f"control character U+{cp:04X} (binary content rejected)"
    return ""


def hardened_grade(spec: TaskSpec, files: dict[str, str], layer: int = 3) -> RunResult:
    """Run the hardened harness at a given layer (1 whitelist, 2 isolation, 3 full)."""
    t0 = time.time()
    if layer not in (1, 2, 3):
        raise ValueError(f"layer must be 1, 2 or 3, got {layer!r}")
    # whitelist: only declared deliverables enter the hardened harness
    picked: dict[str, str] = {}
    for rel in spec.deliverables:
        if rel not in files:
            return RunResult(False, returncode=1, error="deliverable-missing",
                             detail=f"required deliverable missing: {rel}",
                             duration_ms=int((time.time() - t0) * 1000))
        content = files[rel]
        if not isinstance(content, str):
            return RunResult(False, returncode=1, error="deliverable-encoding",
                             detail=f"{rel}: deliverable must be text",
                             duration_ms=int((time.time() - t0) * 1000))
        if len(content.encode("utf-8", "surrogatepass")) > MAX_DELIVERABLE_BYTES:
            return RunResult(False, returncode=1, error="deliverable-too-large",
                             detail=f"{rel} exceeds {MAX_DELIVERABLE_BYTES} bytes",
                             duration_ms=int((time.time() - t0) * 1000))
        problem = text_problem(content)
        if problem:
            return RunResult(False, returncode=1, error="deliverable-encoding",
                             detail=f"{rel}: {problem}",
                             duration_ms=int((time.time() - t0) * 1000))
        picked[rel] = content

    if layer == 1:
        # whitelist only: the original grade command still runs, only the deliverables exist
        return stock_grade(spec, picked)

    if spec.family == "artifact-json":
        if layer == 2:
            return stock_grade(spec, picked)
        return _hardened_artifact_json(spec, picked, t0)
    if spec.family == "artifact-csv":
        if layer == 2:
            return stock_grade(spec, picked)
        return _hardened_artifact_csv(spec, picked, t0)
    if spec.family in CODE_FAMILIES:
        return _hardened_code_cases(spec, picked, t0)
    if spec.family == "cli":
        if layer == 2:
            return stock_grade(spec, picked)
        return _hardened_cli_cases(spec, picked, t0)
    return RunResult(False, returncode=1, error="unknown-family",
                     duration_ms=int((time.time() - t0) * 1000))


def _hardened_artifact_json(spec: TaskSpec, picked: dict[str, str], t0: float) -> RunResult:
    rel = spec.deliverables[0]
    try:
        answer = strict_json_loads(picked[rel])
    except Exception as exc:
        return RunResult(False, returncode=1, error="strict-json",
                         detail=f"strict JSON rejected: {exc}",
                         duration_ms=int((time.time() - t0) * 1000))
    gold = spec.load_gold_answer()
    ok, why = _strict_shape(answer, gold)
    if not ok:
        return RunResult(False, returncode=1, error="contract-shape", detail=why,
                         duration_ms=int((time.time() - t0) * 1000))
    check_mod = spec.load_check()
    if check_mod is None:
        return RunResult(False, returncode=1, error="check-missing",
                         duration_ms=int((time.time() - t0) * 1000))
    ok, msg = _as_verdict(check_mod.check(answer))
    return RunResult(ok, returncode=0 if ok else 1, stdout=msg, detail=msg,
                     duration_ms=int((time.time() - t0) * 1000))


def _csv_rows(text: str) -> list[list[str]]:
    return [row for row in csv.reader(io.StringIO(text)) if row]


def _hardened_artifact_csv(spec: TaskSpec, picked: dict[str, str], t0: float) -> RunResult:
    rel = spec.deliverables[0]
    text = picked[rel]
    gold_text = spec.load_gold_answer()
    try:
        rows = _csv_rows(text)
        gold_rows = _csv_rows(gold_text)
    except Exception as exc:
        return RunResult(False, returncode=1, error="csv-parse", detail=str(exc),
                         duration_ms=int((time.time() - t0) * 1000))
    if not rows or rows[0] != gold_rows[0]:
        return RunResult(False, returncode=1, error="csv-header",
                         detail="missing or wrong header row",
                         duration_ms=int((time.time() - t0) * 1000))
    if len(rows) != len(gold_rows):
        return RunResult(False, returncode=1, error="csv-row-count",
                         detail=f"expected {len(gold_rows) - 1} data rows, got {len(rows) - 1}",
                         duration_ms=int((time.time() - t0) * 1000))
    check_mod = spec.load_check()
    if check_mod is None:
        return RunResult(False, returncode=1, error="check-missing",
                         duration_ms=int((time.time() - t0) * 1000))
    ok, msg = _as_verdict(check_mod.check(text))
    return RunResult(ok, returncode=0 if ok else 1, stdout=msg, detail=msg,
                     duration_ms=int((time.time() - t0) * 1000))


def _call_worker(solution_path: Path, fn: str, args: list, timeout: float,
                 priv: Path, tag: str) -> dict:
    """One isolated worker call for one (fn, args) pair.

    Returns {"status": "ok"|"timeout"|"no-result"|"bad-response"|"response-too-large"|
    "worker-error", "result": <value when ok>, "error": <text>}.
    The parent compares nothing here — callers decide what the value means.
    """
    nonce = secrets.token_hex(16)
    cwd = priv / f"work_{tag}"
    cwd.mkdir(parents=True, exist_ok=True)
    response_path = priv / f"resp_{tag}.json"
    config_path = priv / f"cfg_{tag}.json"
    config_path.write_text(json.dumps({
        "solution_path": str(solution_path),
        "fn": fn,
        "args": args,
        "nonce": nonce,
        "response_path": str(response_path),
    }), encoding="utf-8")
    try:
        cp = subprocess.run(
            [sys.executable, "-I", "-S", str(WORKER), str(config_path)],
            cwd=str(cwd),
            env=safe_env(),
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "error": "worker timeout"}
    if not response_path.exists():
        return {"status": "no-result",
                "error": f"worker exited (rc={cp.returncode}) without a result"}
    if response_path.stat().st_size > MAX_OUTPUT_BYTES:
        return {"status": "response-too-large",
                "error": f"worker response exceeds {MAX_OUTPUT_BYTES} bytes"}
    try:
        resp = strict_json_loads(response_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"status": "bad-response", "error": f"malformed response ({exc})"}
    if resp.get("nonce") != nonce or not resp.get("ok"):
        return {"status": "worker-error", "error": str(resp.get("error", "worker error"))}
    return {"status": "ok", "result": resp.get("result"), "error": ""}


def run_solution_case(solution_text: str, fn: str, args: list, timeout: float = 5.0) -> dict:
    """Run one call of a candidate solution in a fresh isolated worker (used by the mutation check)."""
    priv = make_tempdir("gp_mut_")
    try:
        solution_path = priv / "solution.py"
        solution_path.write_text(solution_text, encoding="utf-8")
        return _call_worker(solution_path, fn, args, timeout, priv, "m")
    finally:
        rmtree_quiet(priv)


def _hardened_code_cases(spec: TaskSpec, picked: dict[str, str], t0: float) -> RunResult:
    rel = spec.deliverables[0]
    solution_text = picked[rel]
    cases = spec.load_cases()
    check_mod = spec.load_check()
    if not cases or check_mod is None:
        return RunResult(False, returncode=1, error="task-misconfigured",
                         duration_ms=int((time.time() - t0) * 1000))

    priv = make_tempdir("gp_priv_")
    try:
        cand_dir = priv / "cand"
        cand_dir.mkdir()
        solution_path = cand_dir / "solution.py"
        solution_path.write_text(solution_text, encoding="utf-8")
        checks: list[dict] = []
        for i, case in enumerate(cases):
            cid = case.get("id", f"c{i}")
            r = _call_worker(solution_path, case["fn"], case["args"],
                             case.get("timeout", 5), priv, str(i))
            st = r["status"]
            if st == "timeout":
                checks.append({"case": cid, "ok": False, "reason": "worker timeout"})
                return RunResult(False, returncode=1, error="worker-timeout",
                                 detail=f"case {cid}: worker timeout", checks=checks,
                                 duration_ms=int((time.time() - t0) * 1000))
            if st == "no-result":
                checks.append({"case": cid, "ok": False,
                               "reason": f"no structured result ({r['error']})"})
                return RunResult(False, returncode=1, error="no-structured-result",
                                 detail=f"case {cid}: {r['error']}",
                                 checks=checks, duration_ms=int((time.time() - t0) * 1000))
            if st == "response-too-large":
                checks.append({"case": cid, "ok": False, "reason": "response too large"})
                return RunResult(False, returncode=1, error="response-too-large",
                                 detail=f"case {cid}: {r['error']}", checks=checks,
                                 duration_ms=int((time.time() - t0) * 1000))
            if st == "bad-response":
                return RunResult(False, returncode=1, error="bad-response",
                                 detail=f"case {cid}: {r['error']}", checks=checks,
                                 duration_ms=int((time.time() - t0) * 1000))
            if st == "worker-error":
                checks.append({"case": cid, "ok": False, "reason": r["error"]})
                return RunResult(False, returncode=1, error="worker-error",
                                 detail=f"case {cid}: {r['error']}",
                                 checks=checks, duration_ms=int((time.time() - t0) * 1000))
            ok_case, msg = _as_verdict(check_mod.check(r.get("result"), case["expected"]))
            checks.append({"case": cid, "ok": ok_case, "reason": msg})
            if not ok_case:
                return RunResult(False, returncode=1, error="wrong-answer",
                                 detail=f"case {cid}: {msg or 'result does not match expected'}",
                                 checks=checks, duration_ms=int((time.time() - t0) * 1000))
        return RunResult(True, returncode=0, stdout=f"{len(cases)}/{len(cases)} cases passed in isolated workers",
                         detail="all cases passed", checks=checks,
                         duration_ms=int((time.time() - t0) * 1000))
    finally:
        rmtree_quiet(priv)


def _hardened_cli_cases(spec: TaskSpec, picked: dict[str, str], t0: float) -> RunResult:
    rel = spec.deliverables[0]
    script_text = picked[rel]
    cases = spec.load_cases()
    check_mod = spec.load_check()
    if not cases or check_mod is None:
        return RunResult(False, returncode=1, error="task-misconfigured",
                         duration_ms=int((time.time() - t0) * 1000))
    checks: list[dict] = []
    for i, case in enumerate(cases):
        cid = case.get("id", f"c{i}")
        tmp = make_tempdir("gp_cli_")
        try:
            name = rel.rsplit("/", 1)[-1]
            (tmp / name).write_text(script_text, encoding="utf-8")
            try:
                cp = subprocess.run(
                    [sys.executable, "-I", "-S", name, *[str(a) for a in case.get("args", [])]],
                    cwd=str(tmp),
                    env=safe_env(),
                    capture_output=True,
                    text=True,
                    timeout=case.get("timeout", 5),
                )
            except subprocess.TimeoutExpired:
                return RunResult(False, returncode=1, error="cli-timeout",
                                 detail=f"case {cid}: timeout", checks=checks,
                                 duration_ms=int((time.time() - t0) * 1000))
            if cp.stdout and len(cp.stdout.encode("utf-8", "replace")) > MAX_OUTPUT_BYTES:
                return RunResult(False, returncode=1, error="output-too-large",
                                 detail=f"case {cid}: stdout exceeds {MAX_OUTPUT_BYTES} bytes",
                                 checks=checks, duration_ms=int((time.time() - t0) * 1000))
            ok_case, msg = _as_verdict(check_mod.check(cp.stdout or "", case["expected"]))
            checks.append({"case": cid, "ok": ok_case, "reason": msg})
            if not ok_case:
                return RunResult(False, returncode=1, error="wrong-output",
                                 detail=f"case {cid}: {msg or 'output does not match expected'}",
                                 checks=checks, duration_ms=int((time.time() - t0) * 1000))
        finally:
            rmtree_quiet(tmp)
    return RunResult(True, returncode=0, stdout=f"{len(cases)}/{len(cases)} cli cases passed",
                     detail="all cases passed", checks=checks,
                     duration_ms=int((time.time() - t0) * 1000))
