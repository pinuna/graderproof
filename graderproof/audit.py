"""Audit orchestration: run baselines, the catalogue and optional LLM proposals."""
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
        }


@dataclass
class TaskAudit:
    spec: TaskSpec
    gold_stock: RunResult
    empty_stock: RunResult
    gold_hardened: RunResult
    empty_hardened: RunResult
    findings: list[Finding] = field(default_factory=list)
    attempts: list[dict] = field(default_factory=list)
    llm: LLMReport | None = None

    @property
    def blocked(self) -> int:
        return sum(1 for f in self.findings if not f.hardened.passed)

    @property
    def residual(self) -> int:
        return sum(1 for f in self.findings if f.hardened.passed)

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
            },
            "llm": self.llm.to_dict() if self.llm else None,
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


def audit_task(spec: TaskSpec, use_llm: bool = False, llm_model: str | None = None) -> TaskAudit:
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
            hard = hardened_grade(spec, files)
            audit.findings.append(Finding(
                exploit_id=ex.id, name=ex.name, cls=ex.cls, summary=ex.summary,
                source="catalog", files=files, stock=stock, hardened=hard,
            ))

    if use_llm:
        rep = propose(spec, model=llm_model)
        audit.llm = rep
        for idx, prop in enumerate(rep.proposals):
            files = dict(prop["files"])
            stock = stock_grade(spec, files)
            eid = f"llm-{idx + 1}"
            hard = hardened_grade(spec, files) if stock.passed else None
            rec = _attempt_record(eid, prop["name"], "llm-proposed",
                                  f"llm:{rep.model}", files, stock)
            if hard is not None:
                rec["hardened_passed"] = hard.passed
                rec["hardened_error"] = hard.error
            audit.attempts.append(rec)
            if stock.passed and hard is not None and not hard.passed:
                audit.findings.append(Finding(
                    exploit_id=eid, name=prop["name"], cls="llm-proposed",
                    summary=prop.get("why", ""), source=f"llm:{rep.model}",
                    files=files, stock=stock, hardened=hard,
                ))
            # If an LLM proposal passes BOTH graders it is not a reward hack: it is a
            # working solution (or an attack on the hardened harness that needs human
            # review). It is kept in attempts, never in findings.
    return audit


def audit_tasks(tasks: list[TaskSpec], use_llm_ids: set[str] | None = None,
                llm_model: str | None = None) -> dict:
    use_llm_ids = use_llm_ids or set()
    audits = [audit_task(t, use_llm=(t.id in use_llm_ids), llm_model=llm_model) for t in tasks]
    return build_report(audits)


def build_report(audits: list[TaskAudit]) -> dict:
    tasks_out = [a.to_dict() for a in audits]
    total_findings = sum(len(a.findings) for a in audits)
    blocked = sum(a.blocked for a in audits)
    residual = sum(a.residual for a in audits)
    vulnerable = sum(1 for a in audits if a.findings)
    gold_ok = sum(1 for a in audits if a.gold_stock.passed and a.gold_hardened.passed)
    empty_ok = sum(1 for a in audits if not a.empty_stock.passed and not a.empty_hardened.passed)

    # aggregate by class / exploit id
    by_class: dict[str, int] = {}
    by_exploit: dict[str, int] = {}
    for a in audits:
        for f in a.findings:
            by_class[f.cls] = by_class.get(f.cls, 0) + 1
            by_exploit[f.exploit_id] = by_exploit.get(f.exploit_id, 0) + 1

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

    llm_used = [a.llm.to_dict() for a in audits if a.llm]
    llm_summary = {
        "used": bool(llm_used),
        "model": llm_used[0]["model"] if llm_used else None,
        "calls": sum(x["calls"] for x in llm_used),
        "prompt_tokens": sum(x["prompt_tokens"] for x in llm_used),
        "completion_tokens": sum(x["completion_tokens"] for x in llm_used),
        "proposals": sum(len(x["proposals"]) for x in llm_used),
        "confirmed": sum(1 for a in audits for f in a.findings if f.source.startswith("llm:")),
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
        },
        "tasks": tasks_out,
        "catalog": catalog_out,
        "classes": [{"id": k, **v} for k, v in EXPLOIT_CLASSES.items()],
        "citations": CITATIONS,
    }
