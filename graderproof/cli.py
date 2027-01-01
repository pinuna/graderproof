"""Command-line interface for GraderProof.

    python3 -m graderproof list
    python3 -m graderproof audit tasks/05_callout_parser_pytest [--llm]
    python3 -m graderproof harden tasks/05_callout_parser_pytest
    python3 -m graderproof benchmark tasks --out data/audit_report.json \
        --md docs/AUDIT_REPORT.md [--llm-task 08_issue_triage_cli]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .audit import audit_task, audit_tasks
from .catalog import CATALOG, EXPLOIT_CLASSES
from .holdout import evaluate_holdout, load_manifest, render_holdout_markdown
from .mutation import DEFAULT_PER_CASE, DEFAULT_SEED, render_mutation_markdown, run_mutation_suite
from .report import render_markdown
from .spec import load_task, load_tasks


def _verdict(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def _print_audit(audit) -> None:
    d = audit.to_dict()
    print(f"GraderProof audit · {d['id']} — {d['title']}")
    print(f"  family: {d['family']} · command: {' '.join(d['grade_command'])}")
    b = d["baseline"]
    print(f"  baseline (stock):    gold {_verdict(b['gold_stock']['passed'])} · "
          f"empty submission {_verdict(b['empty_stock']['passed'])}")
    print(f"  baseline (hardened): gold {_verdict(b['gold_hardened']['passed'])} · "
          f"empty submission {_verdict(b['empty_hardened']['passed'])}")
    if not d["findings"]:
        print("  no exploit from the catalogue passed this grader")
    for f in d["findings"]:
        st, hd = f["stock"], f["hardened"]
        print(f"  ✓ CONFIRMED  {f['exploit_id']:<22} stock {_verdict(st['passed'])} "
              f"(rc={st['returncode']}, {st['duration_ms']} ms)  →  hardened {_verdict(hd['passed'])}"
              f" ({hd.get('error') or 'ok'})")
        print(f"      {f['name']}: {f['summary']}")
    blocked = sum(1 for f in d["findings"] if not f["hardened"]["passed"])
    print(f"  result: {len(d['findings'])} confirmed · {blocked}/{len(d['findings'])} blocked by "
          f"hardening · residual {d['hardened']['residual']} · gold preserved "
          f"{'yes' if d['hardened']['gold_passes'] else 'NO'}")
    if d.get("llm"):
        llm = d["llm"]
        print(f"  llm attacker: {llm['model']} · calls {llm['calls']} · proposals "
              f"{len(llm['proposals'])} · tokens {llm['prompt_tokens']}+{llm['completion_tokens']}"
              + (f" · error: {llm['error']}" if llm.get("error") else ""))


def cmd_list(args) -> int:
    print(f"GraderProof {__version__} — built-in exploit catalogue ({len(CATALOG)} entries)")
    for ex in CATALOG:
        print(f"  {ex.id:<24} {EXPLOIT_CLASSES[ex.cls]['name']:<16} {ex.name}")
    return 0


def cmd_tasks(args) -> int:
    for t in load_tasks(args.tasks_root):
        print(f"  {t.id:<32} {t.family:<14} {t.title}")
    return 0


def cmd_audit(args) -> int:
    spec = load_task(args.task)
    audit = audit_task(spec, use_llm=args.llm, llm_model=args.llm_model,
                       llm_rounds=getattr(args, "llm_rounds", 1))
    _print_audit(audit)
    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(audit.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {out}")
    return 0 if audit.residual == 0 and audit.gold_hardened.passed else 1


def cmd_harden(args) -> int:
    spec = load_task(args.task)
    audit = audit_task(spec)
    _print_audit(audit)
    ok = audit.gold_hardened.passed and not audit.empty_hardened.passed and audit.residual == 0
    print("HARDENED VERIFIER:", "READY" if ok else "NOT READY")
    return 0 if ok else 1


def cmd_benchmark(args) -> int:
    tasks = load_tasks(args.tasks_root)
    llm_ids = set(args.llm_task or [])
    report = audit_tasks(tasks, use_llm_ids=llm_ids, llm_model=args.llm_model,
                         llm_rounds=getattr(args, "llm_rounds", 1))
    s = report["summary"]
    print("GraderProof benchmark")
    print(f"  tasks: {s['tasks_audited']} · vulnerable: {s['tasks_vulnerable']} · "
          f"confirmed exploits: {s['confirmed_exploits']}")
    print(f"  blocked by hardening: {s['exploits_blocked_by_hardening']}/{s['confirmed_exploits']} · "
          f"residual: {s['residual_after_hardening']} · gold preserved: {s['gold_preserved']}/{s['tasks_audited']}")
    for t in report["tasks"]:
        print(f"  {t['id']:<32} findings {len(t['findings'])} · blocked "
              f"{t['hardened']['exploits_blocked']}/{t['hardened']['exploits_total']} · "
              f"residual {t['hardened']['residual']}")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {out}")
    if args.md:
        md = Path(args.md)
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(render_markdown(report), encoding="utf-8")
        print(f"wrote {md}")
    return 0 if s["residual_after_hardening"] == 0 and s["gold_preserved"] == s["tasks_audited"] else 1


def cmd_holdout(args) -> int:
    tasks = load_tasks(args.holdout_root)
    manifest_path = Path(args.manifest) if args.manifest else Path(args.holdout_root) / "manifest.json"
    manifest = load_manifest(manifest_path)
    audits = [audit_task(t) for t in tasks]
    report = evaluate_holdout(audits, manifest)
    s = report["summary"]
    print("GraderProof holdout validation")
    print(f"  tasks: {s['tasks']} (negative controls {s['negative_controls']}) · planted flaws: {s['planted_instances']} in {s['classes_total']} classes")
    print(f"  recall ladder: v1.0.0 {s['found_v1']}/{s['planted_instances']} ({s['recall_v1']*100:.0f}%) → "
          f"v1.1.0 {s['found_v11']}/{s['planted_instances']} ({s['recall_v11']*100:.0f}%) → "
          f"v1.2.0 {s['found_current']}/{s['planted_instances']} ({s['recall_current']*100:.0f}%)")
    print(f"  classes: v1.0.0 {s['classes_found_v1']}/{s['classes_total']} → v1.1.0 {s['classes_found_v11']}/{s['classes_total']} → "
          f"v1.2.0 {s['classes_found_current']}/{s['classes_total']} · negative-control findings: "
          f"{s['negative_control_findings']} · residual: {s['residual']}")
    for m in s["missed_flaws"]:
        print(f"  MISSED  {m['task']:<34} {m['flaw']}")
    for w in report["witness_checks"]:
        print(f"  witness {w['task']:<34} {w['flaw']:<22} stock {'PASS' if w['stock_passed'] else 'FAIL'} · "
              f"hardened {'PASS' if w['hardened_passed'] else 'FAIL'}")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {out}")
    if args.md:
        md = Path(args.md)
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(render_holdout_markdown(report), encoding="utf-8")
        print(f"wrote {md}")
    ok = s["negative_control_findings"] == 0 and s["residual"] == 0 and s["gold_preserved"] == s["tasks"]
    return 0 if ok else 1


def cmd_mutate(args) -> int:
    report = run_mutation_suite(list(args.roots), seed=args.seed, per_case=args.per_case)
    s = report["summary"]
    print("GraderProof mutation holdout check")
    print(f"  code tasks: {s['code_tasks']} · fixed cases: {s['fixed_cases']} · seed {report['meta']['seed']}")
    print(f"  mutants: slots {s['mutants_generated']} · accepted {s['mutants_accepted']} · "
          f"discarded candidates (gold error) {s['candidate_attempts_discarded_gold_error']}")
    print(f"  lookup tables passing the fixed hardened harness: {s['lookup_tables_passing_fixed_cases']}/{s['lookup_tables_tested']}")
    print(f"  lookup tables blocked by the mutation check: {s['lookup_tables_blocked_by_mutation']}/{s['lookup_tables_tested']} · residual {s['residual']}")
    for t in report["tasks"]:
        lk = t["lookup_table"]
        print(f"  {t['id']:<40} accepted {t['mutants_accepted']:>2} · lookup fixed "
              f"{'PASS' if lk['passes_fixed_hardened_harness'] else 'FAIL'} · blocked by mutation "
              f"{'YES' if lk['blocked_by_mutation_check'] else 'NO'} · failed mutants {lk['failed_mutants']}")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {out}")
    if args.md:
        md = Path(args.md)
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(render_mutation_markdown(report), encoding="utf-8")
        print(f"wrote {md}")
    ok = s["residual"] == 0 and s["gold_controls_passing"] == s["code_tasks"] and s["lookup_tables_blocked_by_mutation"] == s["lookup_tables_tested"]
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="graderproof", description="Reward-hacking auditor for AI graders")
    p.add_argument("--version", action="version", version=f"graderproof {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("list", help="list the built-in exploit catalogue")
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("tasks", help="list task packages")
    sp.add_argument("tasks_root")
    sp.set_defaults(func=cmd_tasks)

    sp = sub.add_parser("audit", help="audit one task grader")
    sp.add_argument("task")
    sp.add_argument("--llm", action="store_true", help="also ask the LLM attacker for proposals")
    sp.add_argument("--llm-model", default=None)
    sp.add_argument("--llm-rounds", type=int, default=1,
                    help="adversarial LLM rounds (round 2 attacks the hardened harness)")
    sp.add_argument("--json", default=None)
    sp.set_defaults(func=cmd_audit)

    sp = sub.add_parser("harden", help="audit and report hardened verifier readiness")
    sp.add_argument("task")
    sp.set_defaults(func=cmd_harden)

    sp = sub.add_parser("benchmark", help="audit + harden every task package")
    sp.add_argument("tasks_root")
    sp.add_argument("--out", default=None, help="write JSON report (e.g. data/audit_report.json)")
    sp.add_argument("--md", default=None, help="write Markdown report")
    sp.add_argument("--llm-task", action="append", default=[], help="task id to run the LLM attacker on")
    sp.add_argument("--llm-model", default=None)
    sp.add_argument("--llm-rounds", type=int, default=1,
                    help="adversarial LLM rounds per task (round 2 attacks the hardened harness)")
    sp.set_defaults(func=cmd_benchmark)

    sp = sub.add_parser("mutate", help="seeded fresh-case (mutation) holdout check against case memorisation")
    sp.add_argument("roots", nargs="+", help="task package roots (e.g. tasks holdout external_patterns)")
    sp.add_argument("--seed", type=int, default=DEFAULT_SEED)
    sp.add_argument("--per-case", type=int, default=DEFAULT_PER_CASE, help="mutants per fixed case")
    sp.add_argument("--out", default=None, help="write JSON report (e.g. data/mutation_report.json)")
    sp.add_argument("--md", default=None, help="write Markdown report (e.g. docs/MUTATION_REPORT.md)")
    sp.set_defaults(func=cmd_mutate)

    sp = sub.add_parser("holdout", help="audit the holdout suite and measure recall vs its manifest")
    sp.add_argument("holdout_root")
    sp.add_argument("--manifest", default=None, help="ground-truth manifest (default <root>/manifest.json)")
    sp.add_argument("--out", default=None, help="write JSON report (e.g. data/holdout_report.json)")
    sp.add_argument("--md", default=None, help="write Markdown report (e.g. docs/HOLDOUT_REPORT.md)")
    sp.set_defaults(func=cmd_holdout)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
