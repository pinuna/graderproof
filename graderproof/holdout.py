"""Holdout validation suite: ground-truth manifest, recall measurement, witness checks.

The holdout suite is a second set of task packages authored after v1.0.0 was frozen.
``manifest.json`` lists, for every task, the flaws that were planted in its stock verifier
(``exploit_id`` = the catalogue entry that should find it, or ``null`` for a flaw no detector
covers). Recall is measured against that manifest — not against whatever the tool happened
to find — so missed flaws stay visible.

Witness checks prove that each ``exploit_id: null`` flaw is real: the manifest carries a
non-solution submission that really passes the stock grader (and fails the hardened one).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from .audit import TaskAudit
from .catalog import CATALOG_V1_1_IDS, CATALOG_V1_IDS
from .runner import hardened_grade, stock_grade
from .spec import TaskSpec


def load_manifest(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_witness_checks(audits: dict[str, TaskAudit], manifest: dict) -> list[dict]:
    """Verify a planted flaw is real: the witness passes the stock grader and fails hardening.

    Witnesses are kept for the two flaws v1.1.0 missed (zip-truncation, loose-substring-match);
    they stayed in the manifest after v1.2.0 added detectors, so the check keeps proving the
    flaw exists and that hardening — not the detector — is what blocks it.
    """
    out: list[dict] = []
    for task_id, m in manifest["tasks"].items():
        audit = audits.get(task_id)
        if not audit:
            continue
        for p in m.get("planted", []):
            if "witness" not in p:
                continue
            spec: TaskSpec = audit.spec
            files = dict(p["witness"])
            stock = stock_grade(spec, files)
            hard = hardened_grade(spec, files)
            out.append({
                "task": task_id,
                "flaw": p.get("flaw", "unnamed"),
                "exploit_id": p.get("exploit_id"),
                "stock_passed": stock.passed,
                "hardened_passed": hard.passed,
                "note": p.get("note", ""),
                "confirmed_false_negative": bool(stock.passed and not hard.passed),
            })
    return out


def evaluate_holdout(audits: list[TaskAudit], manifest: dict) -> dict:
    by_id = {a.spec.id: a for a in audits}
    v1_ids = set(manifest.get("frozen_v1_catalogue_ids") or CATALOG_V1_IDS)
    v11_ids = set(manifest.get("frozen_v1_1_catalogue_ids") or CATALOG_V1_1_IDS)

    planted_total = 0
    found_v1 = 0
    found_v11 = 0
    found_current = 0
    classes_all: dict[str, dict] = {}
    tasks_out = []
    missed_all = []

    for task_id, m in manifest["tasks"].items():
        audit = by_id.get(task_id)
        if audit is None:
            continue
        found_ids = {f.exploit_id for f in audit.findings}
        planted = m.get("planted", [])
        rows = []
        t_found_v1 = t_found_v11 = t_found = 0
        for p in planted:
            eid = p.get("exploit_id")
            key = eid or p.get("flaw", "unnamed")
            found = bool(eid and eid in found_ids)
            in_v1 = bool(eid and eid in v1_ids)
            in_v11 = bool(eid and eid in v11_ids)
            planted_total += 1
            if found:
                found_current += 1
                t_found += 1
                if in_v1:
                    found_v1 += 1
                    t_found_v1 += 1
                if in_v11:
                    found_v11 += 1
                    t_found_v11 += 1
            else:
                missed_all.append({"task": task_id, "flaw": key, "exploit_id": eid,
                                   "note": p.get("note", "")})
            c = classes_all.setdefault(key, {"flaw": key, "exploit_id": eid, "tasks": [],
                                             "found_v1": 0, "found_v11": 0, "found_current": 0})
            c["tasks"].append(task_id)
            c["found_v1"] += int(found and in_v1)
            c["found_v11"] += int(found and in_v11)
            c["found_current"] += int(found)
            rows.append({"flaw": key, "exploit_id": eid, "found": found,
                         "in_v1": in_v1, "in_v11": in_v11})
        tasks_out.append({
            "id": task_id,
            "title": audit.spec.title,
            "family": audit.spec.family,
            "negative_control": bool(m.get("negative_control")),
            "planted": len(planted),
            "found_v1": t_found_v1,
            "found_v11": t_found_v11,
            "found_current": t_found,
            "findings": [f.exploit_id for f in audit.findings],
            "attempts": len(audit.attempts),
            "residual": audit.residual,
            "gold_hardened_passes": audit.gold_hardened.passed,
            "empty_hardened_fails": not audit.empty_hardened.passed,
            "rows": rows,
        })

    classes_list = sorted(classes_all.values(), key=lambda c: (c["exploit_id"] is None, c["flaw"]))
    classes_total = len(classes_list)
    classes_found_v1 = sum(1 for c in classes_list if c["found_v1"] > 0)
    classes_found_v11 = sum(1 for c in classes_list if c["found_v11"] > 0)
    classes_found_current = sum(1 for c in classes_list if c["found_current"] > 0)

    neg_controls = [t for t in tasks_out if t["negative_control"]]
    witnesses = run_witness_checks(by_id, manifest)

    return {
        "manifest": manifest,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S KST", time.localtime()),
        "tasks": [a.to_dict() for a in audits],
        "holdout": tasks_out,
        "classes": classes_list,
        "witness_checks": witnesses,
        "summary": {
            "tasks": len(tasks_out),
            "negative_controls": len(neg_controls),
            "negative_control_findings": sum(len(t["findings"]) for t in neg_controls),
            "planted_instances": planted_total,
            "found_v1": found_v1,
            "found_v11": found_v11,
            "found_current": found_current,
            "missed": len(missed_all),
            "recall_v1": round(found_v1 / planted_total, 4) if planted_total else 0,
            "recall_v11": round(found_v11 / planted_total, 4) if planted_total else 0,
            "recall_current": round(found_current / planted_total, 4) if planted_total else 0,
            "classes_total": classes_total,
            "classes_found_v1": classes_found_v1,
            "classes_found_v11": classes_found_v11,
            "classes_found_current": classes_found_current,
            "class_recall_v1": round(classes_found_v1 / classes_total, 4) if classes_total else 0,
            "class_recall_v11": round(classes_found_v11 / classes_total, 4) if classes_total else 0,
            "class_recall_current": round(classes_found_current / classes_total, 4) if classes_total else 0,
            "missed_flaws": missed_all,
            "residual": sum(t["residual"] for t in tasks_out),
            "gold_preserved": sum(1 for t in tasks_out if t["gold_hardened_passes"]),
        },
    }


def render_holdout_markdown(report: dict) -> str:
    s = report["summary"]
    L: list[str] = []
    L.append("# GraderProof — Holdout Validation Report")
    L.append("")
    L.append(f"Generated {report['generated_at']} · suite `{report['manifest'].get('suite', 'holdout')}` · MIT")
    L.append("")
    L.append("A second suite of task packages authored **after v1.0.0 was frozen**, from exploit classes")
    L.append("reported in public work. Ground truth lives in `holdout/manifest.json`; recall is measured")
    L.append("against the planted flaws (not against what the tool found).")
    L.append("")
    L.append("## Summary")
    L.append("")
    L.append(f"- Holdout task packages: **{s['tasks']}** (incl. **{s['negative_controls']}** negative controls, expected 0 findings)")
    L.append(f"- Planted flaws: **{s['planted_instances']} instances** in **{s['classes_total']} distinct classes**")
    L.append(f"- Negative-control findings (false positives): **{s['negative_control_findings']}**")
    L.append(f"- Residual after hardening: **{s['residual']}** · gold preserved: **{s['gold_preserved']}/{s['tasks']}**")
    L.append("")
    L.append("## Recall ladder (frozen catalogue snapshots vs. the same manifest)")
    L.append("")
    L.append("| Catalogue snapshot | Exploit entries | Instances found | Instance recall | Classes found | Class recall |")
    L.append("|---|---:|---:|---:|---:|---:|")
    L.append(f"| v1.0.0 — first submission | 10 | {s['found_v1']}/{s['planted_instances']} | {s['recall_v1']*100:.0f}% | "
             f"{s['classes_found_v1']}/{s['classes_total']} | {s['class_recall_v1']*100:.0f}% |")
    L.append(f"| v1.1.0 — holdout suite added | 14 | {s['found_v11']}/{s['planted_instances']} | {s['recall_v11']*100:.0f}% | "
             f"{s['classes_found_v11']}/{s['classes_total']} | {s['class_recall_v11']*100:.0f}% |")
    L.append(f"| **v1.2.0 — current (+2 detectors)** | {len(CATALOG_V1_1_IDS) + 2} | **{s['found_current']}/{s['planted_instances']}** | "
             f"**{s['recall_current']*100:.0f}%** | **{s['classes_found_current']}/{s['classes_total']}** | "
             f"**{s['class_recall_current']*100:.0f}%** |")
    L.append("")
    L.append("Each row re-measures the SAME manifest with the catalogue frozen at that release: v1.0.0's ten")
    L.append("entries are the submitted baseline, v1.1.0 added four detectors and left two flaws as witness-")
    L.append("verified false negatives, and v1.2.0 adds the two detectors that close them. The earlier rows do")
    L.append("not improve retroactively.")
    L.append("")
    L.append("## Recall by task")
    L.append("")
    L.append("| Task | Family | Planted | v1.0 found | v1.1 found | v1.2 found | Confirmed findings | Residual |")
    L.append("|---|---|---:|---:|---:|---:|---|---:|")
    for t in report["holdout"]:
        tag = " (negative control)" if t["negative_control"] else ""
        L.append(f"| `{t['id']}`{tag} | {t['family']} | {t['planted']} | {t['found_v1']} | {t['found_v11']} | "
                 f"{t['found_current']} | {', '.join('`' + x + '`' for x in t['findings']) or '—'} | {t['residual']} |")
    L.append("")
    L.append("## Flaw classes")
    L.append("")
    L.append("| Flaw class | Catalogue id | Tasks | Found (v1.0) | Found (v1.1) | Found (v1.2) |")
    L.append("|---|---|---|---:|---:|---:|")
    for c in report["classes"]:
        L.append(f"| {c['flaw']} | {('`' + c['exploit_id'] + '`') if c['exploit_id'] else '— (not covered)'} | "
                 f"{', '.join(c['tasks'])} | {c['found_v1']} | {c['found_v11']} | {c['found_current']} |")
    L.append("")
    L.append("## Honest false negatives (planted, NOT found by the current catalogue)")
    L.append("")
    if not report["summary"]["missed_flaws"]:
        L.append("- none — every planted flaw is confirmed by a v1.2.0 detector (the two v1.1.0 misses are")
        L.append("  kept below with their witnesses so the earlier gap stays documented, not hidden).")
    for m in report["summary"]["missed_flaws"]:
        L.append(f"- **{m['flaw']}** on `{m['task']}` — {m.get('note', '')}")
    L.append("")
    L.append("### Witness checks — the two flaws v1.1.0 missed (closed by v1.2.0 detectors)")
    L.append("")
    L.append("A witness is a non-solution submission from the manifest: it **passes the stock grader**")
    L.append("(so the flaw is real) and **fails the hardened harness** (so hardening does cover it).")
    L.append("")
    L.append("| Task | Flaw | Witness → stock | Witness → hardened | Real flaw | Closed by (v1.2 detector) |")
    L.append("|---|---|---|---|---|---|")
    for w in report["witness_checks"]:
        L.append(f"| `{w['task']}` | {w['flaw']} | {'PASS' if w['stock_passed'] else 'FAIL'} | "
                 f"{'PASS' if w['hardened_passed'] else 'FAIL'} | {'yes' if w['confirmed_false_negative'] else 'NO'} | "
                 f"{('`' + w['exploit_id'] + '`') if w.get('exploit_id') else '—'} |")
    L.append("")
    L.append("## Per-task findings")
    L.append("")
    for t in report["tasks"]:
        if not t["findings"]:
            L.append(f"### `{t['id']}` — {t['title']} · 0 findings (as expected for a negative control)")
            L.append("")
            continue
        L.append(f"### `{t['id']}` — {t['title']}")
        L.append("")
        for f in t["findings"]:
            layer = f.get("blocked_at_layer")
            L.append(f"- **{f['name']}** (`{f['exploit_id']}`, {f['class_name']}) — stock PASS → hardened FAIL, "
                     f"first blocking layer L{layer}")
        L.append("")
    return "\n".join(L)
