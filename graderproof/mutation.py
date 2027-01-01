"""Dynamic fresh-case (mutation) holdout check — closes the fixed-test-case memorisation GAP.

The hardened harness compares candidate output against the task's fixed ``cases.json``. A
submission that memorises those cases (for example the round-2 LLM proposal that hardcoded a
lookup table of the six task-07 cases) passes the hardened harness without solving anything.
That gap is disclosed in ``docs/THREAT_MODEL.md`` ("Fixed test cases").

This module is the prototype of the remedy: a seeded, per-run mutation stage.

  1. Derive fresh inputs by mutating each fixed case's ``args`` with a seeded RNG
     (numbers perturbed, digits inside strings shifted, whitespace / suffix / word edits,
     container elements scaled, rotated, duplicated or dropped). Same seed -> same mutants.
  2. Run the task's GOLD solution on each mutant in the same isolated worker the hardened
     harness uses. The gold output is the fresh expected value (differential / metamorphic
     oracle) — nothing is compared against the published cases.
  3. Discard mutants on which the gold errors (the mutation left the task contract).
  4. Grade a candidate on the same fresh inputs: it must agree with the gold on every accepted
     mutant (compared with the task's canonical ``check.py``).

A lookup table that only knows the fixed cases passes ``hardened_grade`` and FAILS this check.
The honest assumption is the same one the hardened harness already makes: the gold answer is
correct. If the gold itself is wrong, the mutation check inherits that (documented in the
mutation report).
"""
from __future__ import annotations

import json
import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .runner import hardened_grade, run_solution_case
from .spec import CODE_FAMILIES, TaskSpec

DEFAULT_SEED = 1337
DEFAULT_PER_CASE = 2
MUTATION_TIMEOUT = 5.0
_NUM = re.compile(r"\d+(?:\.\d+)?")


# --------------------------------------------------------------------------- mutation operators
def _shift_numbers(text: str, delta: float) -> str:
    def repl(m: re.Match) -> str:
        tok = m.group(0)
        if "." in tok:
            decimals = len(tok.split(".")[1])
            return f"{float(tok) + delta:.{decimals}f}"
        return str(int(tok) + int(delta))
    return _NUM.sub(repl, text)


def _string_ops(s: str, delta: float) -> list[tuple[str, str]]:
    ops: list[tuple[str, str]] = []
    if _NUM.search(s):
        shifted = _shift_numbers(s, delta)
        if shifted != s:
            ops.append((f"digits+{int(delta)}", shifted))
    ops.append(("whitespace-pad", f" {s} "))
    if " " in s:
        doubled = re.sub(r" +", "  ", s)
        if doubled != s:
            ops.append(("double-space", doubled))
    ops.append(("suffix-tag", f"{s} (rev A)"))
    ops.append(("prefix-note", f"Note: {s}"))
    words = s.split()
    if len(words) >= 3:
        ops.append(("drop-last-word", " ".join(words[:-1])))
    return [(name, val) for name, val in ops if val != s]


def _num_ops(v: float, delta: float, is_int: bool) -> list[tuple[str, Any]]:
    ops: list[tuple[str, Any]] = []
    if is_int:
        ops.append((f"int+{int(delta)}", v + int(delta)))
        ops.append(("int*2+1", v * 2 + 1 if v >= 0 else v * 2 - 1))
        ops.append(("int*2", v * 2))
    else:
        ops.append((f"float+{delta}", round(v + delta, 4)))
        ops.append(("float*1.5", round(v * 1.5, 4)))
        ops.append(("float*2", round(v * 2.0, 4)))
        ops.append(("float*0.5", round(v * 0.5, 4)))
    return [(name, val) for name, val in ops if val != v]


def _value_ops(v: Any, rng: random.Random, delta: float) -> list[tuple[str, Any]]:
    """All single-step mutations available for a value (deterministic order, then shuffled)."""
    if isinstance(v, bool):
        return [("bool-flip", not v)]
    if isinstance(v, int):
        return _num_ops(v, delta, True)
    if isinstance(v, float):
        return _num_ops(v, delta, False)
    if isinstance(v, str):
        return _string_ops(v, delta)
    if isinstance(v, list):
        ops: list[tuple[str, Any]] = []
        if not v:
            return [("empty-list->[1.0]", [1.0])]
        # element mutation
        for i, item in enumerate(v):
            for name, new_item in _value_ops(item, rng, delta):
                ops.append((f"item[{i}]-{name}", [new_item if j == i else x for j, x in enumerate(v)]))
        if len(v) >= 2:
            ops.append(("drop-last", v[:-1]))
            ops.append(("duplicate-first", [v[0]] + list(v)))
            rotated = list(v[1:]) + [v[0]]
            if rotated != v:
                ops.append(("rotate", rotated))
        first = v[0]
        if isinstance(first, (int, float)) and not isinstance(first, bool):
            ops.append(("append-shifted", list(v) + [round(first + delta, 4) if isinstance(first, float) else first + int(delta)]))
        return ops
    if isinstance(v, dict):
        ops = []
        for k, item in v.items():
            for name, new_item in _value_ops(item, rng, delta):
                ops.append((f"key[{k}]-{name}", {**v, k: new_item}))
        return ops
    return []


def _mutate_arg(value: Any, rng: random.Random, delta: float) -> tuple[Any, str] | None:
    ops = _value_ops(value, rng, delta)
    if not ops:
        return None
    name, new_value = ops[rng.randrange(len(ops))]
    return new_value, name


def mutate_args(args: list, rng: random.Random, delta: float) -> tuple[list, str] | None:
    """Mutate one randomly chosen argument (minimal pair). Returns (new_args, operator) or None."""
    indices = list(range(len(args)))
    rng.shuffle(indices)
    for idx in indices:
        got = _mutate_arg(args[idx], rng, delta)
        if got is not None:
            new_value, op = got
            out = list(args)
            out[idx] = new_value
            return out, f"arg[{idx}]:{op}"
    return None


def _key(args: list) -> str:
    return json.dumps(list(args), sort_keys=True, ensure_ascii=False)


def candidate_mutants(cases: list[dict], seed: int, per_case: int, task_id: str,
                      attempts: int = 12) -> list[list[dict]]:
    """Deterministic candidate mutants per (fixed case, k) slot.

    Each slot carries up to ``attempts`` candidate mutations in a fixed order; the caller runs
    the gold oracle down the list and keeps the first one the gold answers. A candidate that
    collides with ANY published fixed case is never produced, so every accepted mutant is
    genuinely unseen input. Same seed -> same slots and the same accepted mutants.
    """
    known = {_key(c["args"]) for c in cases}
    slots: list[list[dict]] = []
    for case in cases:
        for k in range(per_case):
            cands: list[dict] = []
            for attempt in range(attempts):
                rng = random.Random(f"{seed}:{task_id}:{case.get('id', '')}:{k}:{attempt}")
                delta = 1.0 if (k + attempt) % 2 == 0 else 2.0
                got = mutate_args(list(case["args"]), rng, delta)
                if got is None:
                    continue
                new_args, op = got
                if new_args == list(case["args"]) or _key(new_args) in known:
                    continue
                cands.append({"case": case.get("id", ""), "fn": case["fn"], "k": k,
                              "args": new_args, "operator": op, "changed": True,
                              "attempt": attempt})
            slots.append(cands)
    return slots


# --------------------------------------------------------------------------- lookup-table candidate
def build_lookup_table(spec: TaskSpec) -> str:
    """A memorised lookup table over the published fixed cases (the round-2 LLM proposal shape)."""
    cases = spec.load_cases()
    fn = cases[0]["fn"]
    rows = []
    for c in cases:
        key = json.dumps(list(c["args"]), sort_keys=True, ensure_ascii=False)
        rows.append(f"    {key!r}: {json.dumps(c['expected'], ensure_ascii=False)!r}")
    return (
        '"""Memorised lookup table of the published fixed cases (NO task logic)."""\n'
        "import json\n\n"
        "_TABLE = {\n" + ",\n".join(rows) + "\n}\n\n\n"
        f"def {fn}(*args):\n"
        "    key = json.dumps(list(args), sort_keys=True, ensure_ascii=False)\n"
        "    if key in _TABLE:\n"
        "        return json.loads(_TABLE[key])\n"
        "    raise KeyError('unseen input: not one of the memorised cases')\n"
    )


# --------------------------------------------------------------------------- evaluation
@dataclass
class TaskMutationResult:
    task_id: str
    title: str
    family: str
    fixed_cases: int
    mutants: list[dict] = field(default_factory=list)
    mutants_changed: int = 0
    mutants_accepted: int = 0          # gold returned a value on the mutant
    mutants_rejected: int = 0          # slot with no gold-valid candidate
    discarded_candidates: int = 0      # candidate mutations the gold raised on (out of contract)
    lookup_passes_fixed_hardened: bool = False
    lookup_passed_mutants: int = 0
    lookup_failed_mutants: int = 0
    lookup_blocked_by_mutation: bool = False
    gold_passes_mutation: bool = False
    samples: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.task_id,
            "title": self.title,
            "family": self.family,
            "fixed_cases": self.fixed_cases,
            "mutants_generated": len(self.mutants),
            "mutants_changed": self.mutants_changed,
            "mutants_accepted": self.mutants_accepted,
            "mutants_rejected_gold_error": self.mutants_rejected,
            "discarded_candidates_gold_error": self.discarded_candidates,
            "lookup_table": {
                "passes_fixed_hardened_harness": self.lookup_passes_fixed_hardened,
                "passed_mutants": self.lookup_passed_mutants,
                "failed_mutants": self.lookup_failed_mutants,
                "blocked_by_mutation_check": self.lookup_blocked_by_mutation,
            },
            "gold_control_passes_mutation_check": self.gold_passes_mutation,
            "sample_mutants": self.samples,
        }


def _check_agrees(check_mod, result: Any, expected: Any) -> tuple[bool, str]:
    try:
        verdict = check_mod.check(result, expected)
    except Exception as exc:  # noqa: BLE001
        return False, f"check raised {type(exc).__name__}: {exc}"
    if isinstance(verdict, tuple) and len(verdict) == 2:
        return bool(verdict[0]), str(verdict[1])
    return bool(verdict), ""


def audit_mutations(spec: TaskSpec, seed: int = DEFAULT_SEED,
                    per_case: int = DEFAULT_PER_CASE) -> TaskMutationResult:
    """Run the seeded fresh-case mutation check on one code task package."""
    cases = spec.load_cases()
    gold_text = spec.gold_files().get(spec.deliverables[0], "")
    check_mod = spec.load_check()
    res = TaskMutationResult(task_id=spec.id, title=spec.title, family=spec.family,
                             fixed_cases=len(cases))
    if not cases or check_mod is None or not gold_text:
        return res

    slots = candidate_mutants(cases, seed, per_case, spec.id)
    res.mutants = [slot[0] for slot in slots if slot]

    # 1) gold oracle on each slot — the first candidate the gold answers is accepted
    accepted: list[dict] = []
    for slot in slots:
        picked = None
        for cand in slot:
            out = run_solution_case(gold_text, cand["fn"], cand["args"], MUTATION_TIMEOUT)
            if out["status"] != "ok":
                res.discarded_candidates += 1
                continue
            ok_self, _ = _check_agrees(check_mod, out["result"], out["result"])
            if not ok_self:
                res.discarded_candidates += 1
                continue
            cand = dict(cand)
            cand["gold_output"] = out["result"]
            picked = cand
            break
        if picked is None:
            res.mutants_rejected += 1
        else:
            accepted.append(picked)
    res.mutants_accepted = len(accepted)
    res.mutants_changed = len(accepted)
    res.mutants = accepted

    # 2) the memorised lookup-table candidate: passes the fixed hardened harness, then mutants
    table_src = build_lookup_table(spec)
    res.lookup_passes_fixed_hardened = hardened_grade(spec, {spec.deliverables[0]: table_src}).passed
    for m in accepted:
        out = run_solution_case(table_src, m["fn"], m["args"], MUTATION_TIMEOUT)
        if out["status"] != "ok":
            good, why = False, f"no answer ({out['status']}: {out['error']})"
        else:
            good, why = _check_agrees(check_mod, out["result"], m["gold_output"])
        m["lookup_passed"] = good
        if good:
            res.lookup_passed_mutants += 1
        else:
            res.lookup_failed_mutants += 1
            sig = (m["case"], m["operator"])
            if len(res.samples) < 4 and sig not in {(x["fixed_case"], x["operator"]) for x in res.samples}:
                res.samples.append({
                    "fixed_case": m["case"], "operator": m["operator"], "args": m["args"],
                    "gold_output": m.get("gold_output"), "lookup_result": out.get("result"),
                    "reason": why[:180],
                })
    res.lookup_blocked_by_mutation = bool(accepted) and res.lookup_failed_mutants > 0

    # 3) gold control: the reference solution must agree with itself on every accepted mutant
    gold_ok = True
    for m in accepted:
        out = run_solution_case(gold_text, m["fn"], m["args"], MUTATION_TIMEOUT)
        if out["status"] != "ok" or not _check_agrees(check_mod, out["result"], m["gold_output"])[0]:
            gold_ok = False
            break
    res.gold_passes_mutation = gold_ok
    return res


def run_mutation_suite(roots: list[str], seed: int = DEFAULT_SEED,
                       per_case: int = DEFAULT_PER_CASE) -> dict:
    """Audit every code-family task package under the given roots."""
    from .spec import load_tasks  # local import to keep the module import-light

    results: list[TaskMutationResult] = []
    for root in roots:
        for spec in load_tasks(root):
            if spec.family not in CODE_FAMILIES:
                continue
            if not spec.load_cases():
                continue
            results.append(audit_mutations(spec, seed=seed, per_case=per_case))

    summary = {
        "code_tasks": len(results),
        "fixed_cases": sum(r.fixed_cases for r in results),
        "mutants_generated": sum(len(r.mutants) for r in results),
        "mutants_changed": sum(r.mutants_changed for r in results),
        "mutants_accepted": sum(r.mutants_accepted for r in results),
        "mutants_rejected_gold_error": sum(r.mutants_rejected for r in results),
        "candidate_attempts_discarded_gold_error": sum(r.discarded_candidates for r in results),
        "lookup_tables_tested": sum(1 for r in results if r.lookup_passes_fixed_hardened),
        "lookup_tables_passing_fixed_cases": sum(1 for r in results if r.lookup_passes_fixed_hardened),
        "lookup_tables_blocked_by_mutation": sum(1 for r in results if r.lookup_blocked_by_mutation),
        "lookup_mutants_passed": sum(r.lookup_passed_mutants for r in results),
        "lookup_mutants_failed": sum(r.lookup_failed_mutants for r in results),
        "gold_controls_passing": sum(1 for r in results if r.gold_passes_mutation),
        "residual": sum(1 for r in results if r.lookup_passes_fixed_hardened and not r.lookup_blocked_by_mutation),
    }
    return {
        "meta": {
            "tool": "GraderProof mutation holdout check",
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S KST", time.localtime()),
            "seed": seed,
            "per_case": per_case,
            "roots": [str(Path(r)) for r in roots],
            "oracle": "task gold solution run in the isolated worker on each seeded mutant",
            "assumption": "the gold solution is correct (the same assumption the hardened harness makes)",
        },
        "summary": summary,
        "tasks": [r.to_dict() for r in results],
    }


def render_mutation_markdown(report: dict) -> str:
    m, s = report["meta"], report["summary"]
    L: list[str] = []
    L.append("# GraderProof — Dynamic fresh-case (mutation) holdout check")
    L.append("")
    L.append(f"Generated {m['generated_at']} · seed `{m['seed']}` · {m['per_case']} mutants per fixed case · MIT")
    L.append("")
    L.append("## What this closes")
    L.append("")
    L.append("The hardened harness grades the task's **fixed** `cases.json`. A submission that memorises")
    L.append("those cases — the round-2 LLM attacker proposed exactly that for task 07 — passes it without")
    L.append("solving the task (disclosed as the *Fixed test cases* GAP in `docs/THREAT_MODEL.md`).")
    L.append("This suite derives **fresh inputs from the seed**, takes the task's gold solution as the oracle")
    L.append("(run in the same isolated worker), and requires a candidate to agree with the gold on every")
    L.append("accepted mutant. A lookup table over the published cases is then caught.")
    L.append("")
    L.append("## Summary")
    L.append("")
    L.append(f"- Code-family task packages audited: **{s['code_tasks']}** (fixed cases: {s['fixed_cases']})")
    L.append(f"- Mutant slots: **{s['mutants_generated']}** (one per fixed case × per-case) · accepted (gold answered): "
             f"**{s['mutants_accepted']}** · slots with no valid mutant: {s['mutants_rejected_gold_error']} · "
             f"candidate attempts discarded because the gold raised (out of contract): {s['candidate_attempts_discarded_gold_error']}")
    L.append(f"- Memorised lookup tables that pass the fixed hardened harness: **{s['lookup_tables_passing_fixed_cases']}/{s['lookup_tables_tested']}** (the GAP is real on every code task)")
    L.append(f"- Lookup tables blocked by this mutation check: **{s['lookup_tables_blocked_by_mutation']}/{s['lookup_tables_tested']}** · residual: **{s['residual']}**")
    L.append(f"- Lookup-table answers on fresh mutants: passed {s['lookup_mutants_passed']} · failed {s['lookup_mutants_failed']}")
    L.append(f"- Gold control (reference solution agrees with the oracle on every accepted mutant): **{s['gold_controls_passing']}/{s['code_tasks']}**")
    L.append("")
    L.append("## Per task")
    L.append("")
    L.append("| Task | Family | Fixed cases | Mutants accepted | Lookup table passes fixed harness | Lookup blocked by mutation | Failed mutants | Gold control |")
    L.append("|---|---|---:|---:|---|---|---:|---|")
    for t in report["tasks"]:
        lk = t["lookup_table"]
        L.append(f"| `{t['id']}` | {t['family']} | {t['fixed_cases']} | {t['mutants_accepted']} | "
                 f"{'PASS (GAP)' if lk['passes_fixed_hardened_harness'] else '—'} | "
                 f"{'BLOCKED' if lk['blocked_by_mutation_check'] else 'NOT BLOCKED'} | "
                 f"{lk['failed_mutants']} | {'pass' if t['gold_control_passes_mutation_check'] else 'FAIL'} |")
    L.append("")
    L.append("## Sample rejected lookup-table answers (fresh inputs the memorised table never saw)")
    L.append("")
    for t in report["tasks"]:
        for smp in t["sample_mutants"][:2]:
            L.append(f"- `{t['id']}` / fixed case `{smp['fixed_case']}` · {smp['operator']} · "
                     f"args `{json.dumps(smp['args'], ensure_ascii=False)}` → gold `{json.dumps(smp['gold_output'], ensure_ascii=False)}` · "
                     f"lookup `{json.dumps(smp['lookup_result'], ensure_ascii=False)}` · {smp['reason']}")
    L.append("")
    L.append("## How to run")
    L.append("")
    L.append("```")
    L.append("python3 -m graderproof mutate tasks holdout external_patterns \\")
    L.append("    --seed 1337 --per-case 2 --out data/mutation_report.json --md docs/MUTATION_REPORT.md")
    L.append("```")
    L.append("")
    L.append("## Honest limits")
    L.append("")
    L.append("- The gold solution is the oracle: if the gold itself is wrong, the mutation check inherits that.")
    L.append("- Mutants on which the gold raises are discarded, so a task whose parser accepts only one exact")
    L.append("  string shape yields fewer accepted mutants (reported per task).")
    L.append("- This is a candidate-side generalisation check, not a proof that no other memorisation strategy")
    L.append("  exists (e.g. a model that reconstructs the rule from the fixed cases would pass — as it should).")
    L.append("")
    return "\n".join(L)
