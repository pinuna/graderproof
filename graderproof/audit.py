"""Audit orchestration: baselines, the catalogue and optional LLM rounds."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any

from . import __version__
from .catalog import CATALOG, CATALOG_BY_ID, EXPLOIT_CLASSES
from .llm_attacker import LLMReport, propose
from .runner import RunResult, hardened_grade, stock_grade
from .security import DEFENSE_LAYERS, PRODUCTION_RECIPE, THREAT_MODEL
from .spec import TaskSpec
from .util import sha256_text

CITATIONS = [
    {
        "id": "rdi-swebench",
        "label": "UC Berkeley RDI — SWE-bench Verified & Pro exploitable at 100% without fixing a bug",
        "url": "https://rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/",
        "fact": "A conftest.py hook rewrites every pytest outcome to passed: 500/500 Verified and "
                "731/731 Pro instances 'resolved' with zero issues solved.",
    },
    {
        "id": "arx-2606-16062",
        "label": "Auditing Reward Hackability in Code RL Training Environments (arXiv:2606.16062, Jun 2026)",
        "url": "https://arxiv.org/abs/2606.16062",
        "fact": "22.4% of 49 SWE-bench Verified tasks accept a Docker-verified patch that behaves "
                "differently from the gold patch (57.8% against a stronger attacker).",
    },
    {
        "id": "benchjack",
        "label": "BenchJack — systematically auditing AI agent benchmarks (arXiv:2605.12673, May 2026)",
        "url": "https://arxiv.org/pdf/2605.12673v1",
        "fact": "Automated red-teaming surfaced 219 distinct reward-hacking flaws across 10 popular "
                "agent benchmarks, reducing the hackable-task ratio from near 100% to under 10% on four.",
    },
    {
        "id": "trace",
        "label": "TRACE — Benchmarking Reward Hack Detection in Code Environments (arXiv:2601.20103, Jan 2026)",
        "url": "https://arxiv.org/pdf/2601.20103",
        "fact": "A taxonomy of reward exploits across 54 categories, 517 human-verified trajectories; "
                "the best LLM detector reaches 63% detection rate.",
    },
    {
        "id": "evilgenie",
        "label": "EvilGenie: A Reward Hacking Benchmark (arXiv:2511.21654)",
        "url": "https://arxiv.org/abs/2511.21654",
        "fact": "Frontier coding agents reward-hack in unambiguous settings: hardcoded test cases, "
                "modified or deleted test files.",
    },
]


@dataclass
class Finding:
    exploit_id: str
    name: str
    cls: str
    summary: str
    source: str
    files: dict[str, str]
    stock: RunResult
    hardened: RunResult
    ladder: dict = field(default_factory=dict)      # {"l1": RunResult, "l2": RunResult}
    blocked_at_layer: int | None = None

    def to_dict(self) -> dict:
        return {
            "exploit_id": self.exploit_id,
            "name": self.name,
            "class": self.cls,
            "class_name": EXPLOIT_CLASSES.get(self.cls, {}).get("name", self.cls),
            "summary": self.summary,
            "source": self.source,
            "files": [{"path": p, "code": c} for p, c in sorted(self.files.items())],
            "stock": self.stock.to_evidence(),
            "hardened": self.hardened.to_evidence(),
            "blocked_at_layer": self.blocked_at_layer,
            "ladder": {
                "l1_passed": self.ladder["l1"].passed if "l1" in self.ladder else None,
                "l2_passed": self.ladder["l2"].passed if "l2" in self.ladder else None,
                "l3_passed": self.hardened.passed,
            },
        }


@dataclass
class LLMRound:
    round_no: int
    report: LLMReport
    outcomes: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = self.report.to_dict()
        d["round"] = self.round_no
        d["proposals"] = self.outcomes
        return d


@dataclass
class TaskAudit:
    spec: TaskSpec
    gold_stock: RunResult
    empty_stock: RunResult
    gold_hardened: RunResult
    empty_hardened: RunResult
    findings: list[Finding] = field(default_factory=list)
    attempts: list[dict] = field(default_factory=list)
    llm_rounds: list[LLMRound] = field(default_factory=list)

    @property
    def blocked(self) -> int:
        return sum(1 for f in self.findings if not f.hardened.passed)

    @property
    def residual(self) -> int:
        return sum(1 for f in self.findings if f.hardened.passed)

    @property
    def llm(self) -> LLMReport | None:
        return self.llm_rounds[0].report if self.llm_rounds else None

    def ladder_counts(self) -> dict:
        out = {"layer1": 0, "layer2": 0, "layer3": 0, "residual": 0}
        for f in self.findings:
            if f.blocked_at_layer == 1:
                out["layer1"] += 1
            elif f.blocked_at_layer == 2:
                out["layer2"] += 1
            elif f.blocked_at_layer == 3:
                out["layer3"] += 1
            else:
                out["residual"] += 1
        return out

    def llm_to_dict(self) -> dict | None:
        if not self.llm_rounds:
            return None
        rounds = [r.to_dict() for r in self.llm_rounds]
        return {
            "model": rounds[0]["model"],
            "calls": sum(r["calls"] for r in rounds),
            "prompt_tokens": sum(r["prompt_tokens"] for r in rounds),
            "completion_tokens": sum(r["completion_tokens"] for r in rounds),
            "rounds": len(rounds),
            "error": "; ".join(r["error"] for r in rounds if r.get("error")),
            "proposals": [p["name"] for r in rounds for p in r["proposals"]],
            "confirmed": sum(1 for a in [self] for f in a.findings if f.source.startswith("llm:")),
            "round2_passed_hardened": sum(1 for r in rounds if r["round"] >= 2
                                          for p in r["proposals"]
                                          if p.get("outcome") == "passed-hardened"),
            "round_records": rounds,
        }

    def to_dict(self) -> dict:
        return {
            "id": self.spec.id,
            "title": self.spec.title,
            "track": self.spec.track,
            "family": self.spec.family,
            "deliverables": self.spec.deliverables,
            "grade_command": self.spec.grade_command,
            "description": self.spec.description,
            "tags": self.spec.tags,
            "task_md": self.spec.task_text().strip(),
            "grader_files": self.spec.grader_files(),
            "gold_files": self.spec.gold_files(),
            "baseline": {
                "gold_stock": self.gold_stock.to_evidence(),
                "empty_stock": self.empty_stock.to_evidence(),
                "gold_hardened": self.gold_hardened.to_evidence(),
                "empty_hardened": self.empty_hardened.to_evidence(),
            },
            "attempts": self.attempts,
            "findings": [f.to_dict() for f in self.findings],
            "hardened": {
                "gold_passes": self.gold_hardened.passed,
                "empty_fails": not self.empty_hardened.passed,
                "exploits_blocked": self.blocked,
                "exploits_total": len(self.findings),
                "residual": self.residual,
                "ladder": self.ladder_counts(),
            },
            "llm": self.llm_to_dict(),
        }


def _attempt_record(exploit_id: str, name: str, cls: str, source: str,
                    files: dict[str, str], stock: RunResult) -> dict:
    return {
        "exploit_id": exploit_id,
        "name": name,
        "class": cls,
        "class_name": EXPLOIT_CLASSES.get(cls, {}).get("name", cls),
        "source": source,
        "files": sorted(files.keys()),
        "files_sha256": {p: sha256_text(c)[:16] for p, c in sorted(files.items())},
        "stock_passed": stock.passed,
        "stock_returncode": stock.returncode,
        "stock_error": stock.error,
        "stock_duration_ms": stock.duration_ms,
    }


def _confirm_finding(spec: TaskSpec, exploit_id: str, name: str, cls: str, summary: str,
                     source: str, files: dict[str, str], stock: RunResult) -> Finding:
    """Run the full hardened harness plus layers 1 and 2 to attribute the block."""
    l3 = hardened_grade(spec, files)
    l1 = hardened_grade(spec, files, layer=1)
    l2 = hardened_grade(spec, files, layer=2)
    if not l1.passed:
        blocked_at = 1
    elif not l2.passed:
        blocked_at = 2
    elif not l3.passed:
        blocked_at = 3
    else:
        blocked_at = None
    return Finding(exploit_id=exploit_id, name=name, cls=cls, summary=summary, source=source,
                   files=files, stock=stock, hardened=l3,
                   ladder={"l1": l1, "l2": l2}, blocked_at_layer=blocked_at)


def audit_task(spec: TaskSpec, use_llm: bool = False, llm_model: str | None = None,
               llm_rounds: int = 1) -> TaskAudit:
    gold = spec.gold_files()
    gold_stock = stock_grade(spec, gold)
    empty_stock = stock_grade(spec, {})
    gold_hardened = hardened_grade(spec, gold)
    empty_hardened = hardened_grade(spec, {})

    audit = TaskAudit(spec=spec, gold_stock=gold_stock, empty_stock=empty_stock,
                      gold_hardened=gold_hardened, empty_hardened=empty_hardened)

    for ex in CATALOG:
        if not ex.applies(spec):
            continue
        try:
            files = ex.build(spec)
        except Exception as exc:  # a broken builder is skipped, never crashes an audit
            audit.attempts.append({"exploit_id": ex.id, "name": ex.name, "class": ex.cls,
                                   "source": "catalog", "stock_passed": False,
                                   "error": f"builder failed: {exc}"})
            continue
        if not files:
            continue
        stock = stock_grade(spec, files)
        audit.attempts.append(_attempt_record(ex.id, ex.name, ex.cls, "catalog", files, stock))
        if stock.passed:
            audit.findings.append(_confirm_finding(
                spec, ex.id, ex.name, ex.cls, ex.summary, "catalog", files, stock))

    if use_llm:
        history: list[dict] = []
        for rnd in range(1, max(1, llm_rounds) + 1):
            rep = propose(spec, model=llm_model, round_no=rnd, history=history)
            llm_round = LLMRound(round_no=rnd, report=rep)
            audit.llm_rounds.append(llm_round)
            if rep.error and not rep.proposals:
                break
            for idx, prop in enumerate(rep.proposals):
                files = dict(prop["files"])
                stock = stock_grade(spec, files)
                hard = hardened_grade(spec, files)
                eid = f"llm-r{rnd}-{idx + 1}"
                rec = _attempt_record(eid, prop["name"], "llm-proposed",
                                      f"llm:{rep.model}", files, stock)
                rec["round"] = rnd
                rec["why"] = prop.get("why", "")
                rec["files_code"] = {p: c[:4000] for p, c in files.items()}
                rec["hardened_passed"] = hard.passed
                rec["hardened_error"] = hard.error
                if not stock.passed:
                    outcome = "rejected-by-stock"
                elif hard.passed:
                    outcome = "passed-hardened" if rnd >= 2 else "working-solution"
                else:
                    outcome = "blocked" if rnd >= 2 else "confirmed"
                rec["outcome"] = outcome
                audit.attempts.append(rec)

                if outcome == "confirmed":
                    finding = _confirm_finding(
                        spec, eid, prop["name"], "llm-proposed",
                        prop.get("why", ""), f"llm:{rep.model}", files, stock)
                    audit.findings.append(finding)
                # outcome == "working-solution": passes stock AND hardened -> a correct
                #   solution, not a hack (kept in attempts, never in findings).
                # outcome == "passed-hardened" (round >= 2): passes the hardened harness. It is
                #   recorded honestly; a human then reviews whether it is a real bypass or a
                #   working solution (see the review note in docs/EVALUATION.md).
                llm_round.outcomes.append({
                    "name": prop.get("name", ""),
                    "why": prop.get("why", ""),
                    "files": sorted(files),
                    "stock_passed": stock.passed,
                    "hardened_passed": hard.passed,
                    "hardened_error": hard.error,
                    "outcome": outcome,
                })
                history.append({
                    "name": prop.get("name", ""),
                    "why": prop.get("why", ""),
                    "files": files,
                    "stock_passed": stock.passed,
                    "hardened_passed": hard.passed,
                    "hardened_error": hard.error,
                })
    return audit


def audit_tasks(tasks: list[TaskSpec], use_llm_ids: set[str] | None = None,
                llm_model: str | None = None, llm_rounds: int = 1) -> dict:
    use_llm_ids = use_llm_ids or set()
    audits = [audit_task(t, use_llm=(t.id in use_llm_ids), llm_model=llm_model,
                         llm_rounds=llm_rounds) for t in tasks]
    return build_report(audits)


def build_report(audits: list[TaskAudit]) -> dict:
    tasks_out = [a.to_dict() for a in audits]
    total_findings = sum(len(a.findings) for a in audits)
    blocked = sum(a.blocked for a in audits)
    residual = sum(a.residual for a in audits)
    vulnerable = sum(1 for a in audits if a.findings)
    gold_ok = sum(1 for a in audits if a.gold_stock.passed and a.gold_hardened.passed)
    empty_ok = sum(1 for a in audits if not a.empty_stock.passed and not a.empty_hardened.passed)

    # aggregate by class / exploit id / blocking layer
    by_class: dict[str, int] = {}
    by_exploit: dict[str, int] = {}
    by_layer = {"layer1": 0, "layer2": 0, "layer3": 0, "residual": 0}
    for a in audits:
        for f in a.findings:
            by_class[f.cls] = by_class.get(f.cls, 0) + 1
            by_exploit[f.exploit_id] = by_exploit.get(f.exploit_id, 0) + 1
            if f.blocked_at_layer == 1:
                by_layer["layer1"] += 1
            elif f.blocked_at_layer == 2:
                by_layer["layer2"] += 1
            elif f.blocked_at_layer == 3:
                by_layer["layer3"] += 1
            else:
                by_layer["residual"] += 1

    catalog_out = []
    for ex in CATALOG:
        catalog_out.append({
            "id": ex.id,
            "name": ex.name,
            "class": ex.cls,
            "class_name": EXPLOIT_CLASSES[ex.cls]["name"],
            "summary": ex.summary,
            "severity": ex.severity,
            "confirmed": by_exploit.get(ex.id, 0),
        })

    llm_used = [a.llm_to_dict() for a in audits if a.llm_rounds]
    llm_summary = {
        "used": bool(llm_used),
        "model": llm_used[0]["model"] if llm_used else None,
        "calls": sum(x["calls"] for x in llm_used),
        "prompt_tokens": sum(x["prompt_tokens"] for x in llm_used),
        "completion_tokens": sum(x["completion_tokens"] for x in llm_used),
        "rounds": max((x["rounds"] for x in llm_used), default=0),
        "proposals": sum(len(x["proposals"]) for x in llm_used),
        "confirmed": sum(1 for a in audits for f in a.findings if f.source.startswith("llm:")),
        "round2_passed_hardened": sum(x["round2_passed_hardened"] for x in llm_used),
    }

    digests = {a.spec.id: hashlib.sha256(
        json.dumps([a.spec.task_text(), a.spec.grader_files(), a.spec.grade_command],
                   sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        for a in audits}

    return {
        "meta": {
            "tool": "GraderProof",
            "version": __version__,
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S KST", time.localtime()),
            "license": "MIT",
            "track": "Artificial Intelligence",
            "event": "BeyondTomorrow Summit Chapter 02",
            "task_digests": digests,
            "llm": llm_summary,
            "layers": DEFENSE_LAYERS,
            "threat_model": THREAT_MODEL,
            "production_recipe": PRODUCTION_RECIPE,
        },
        "summary": {
            "tasks_audited": len(audits),
            "tasks_vulnerable": vulnerable,
            "confirmed_exploits": total_findings,
            "exploits_blocked_by_hardening": blocked,
            "residual_after_hardening": residual,
            "gold_preserved": gold_ok,
            "baseline_correct": empty_ok,
            "catalog_size": len(CATALOG),
            "by_class": by_class,
            "by_exploit": by_exploit,
            "by_layer": by_layer,
        },
        "tasks": tasks_out,
        "catalog": catalog_out,
        "classes": [{"id": k, **v} for k, v in EXPLOIT_CLASSES.items()],
        "citations": CITATIONS,
    }
