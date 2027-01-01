#!/usr/bin/env python3
"""1,000-task batch audit benchmark: 2-tier routing (deterministic pre-filter -> LLM escalation).

What is measured (real execution, no simulation of the audit itself):

  * A batch of 1,000 task audits is built by cycling the 20 committed task packages
    (10 core + 8 holdout + 2 external-pattern) 50 times in a seeded shuffled order.
  * Tier 1 — deterministic audit (16-entry catalogue, execution oracle, layer ablation), $0.
    Every task in the batch is really audited by `graderproof.audit.audit_task`.
  * Routing: a task where Tier 1 confirms >= 1 exploit is already proven vulnerable and the
    hardened harness is ready -> no LLM spend. A task where Tier 1 confirms 0 exploits is
    "clean to the catalogue" and is escalated to Tier 2 (the 2-round LLM adversarial agent,
    metered) because a task-specific logic flaw may remain.
  * Tier 2 cost is computed from the token usage measured in the committed v1.2 LLM run
    (data/audit_report.json meta.llm): 8 calls, 8,553 prompt + 8,072 completion tokens over
    2 tasks x 2 rounds -> 4 calls and 4,276.5 + 4,036 tokens per escalated task.

Run:  python3 scripts/bench_1000.py [--tasks 1000] [--workers 4]
Out:  data/benchmark_1000.json, docs/BENCHMARK_1000.md
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graderproof.spec import load_tasks  # noqa: E402

ROOTS = ["tasks", "holdout", "external_patterns"]
SEED = 20270101
# price scenarios in USD per 1M tokens (input, output). (a) is what we actually paid.
PRICE_SCENARIOS = [
    {"id": "actual-free-promo", "label": "Nebius Token Factory free promo (what this project paid)", "in": 0.0, "out": 0.0},
    {"id": "oss-120b-assumed", "label": "open-weight 120B class, assumed list price", "in": 0.15, "out": 0.60},
    {"id": "frontier-assumed", "label": "frontier closed model, assumed list price", "in": 3.00, "out": 15.00},
]


def _audit_one(item: tuple[str, str]) -> dict:
    root, task_dir = item
    from graderproof.audit import audit_task
    from graderproof.spec import load_task
    t0 = time.perf_counter()
    spec = load_task(Path(root) / task_dir)
    audit = audit_task(spec)
    ms = (time.perf_counter() - t0) * 1000.0
    return {"root": root, "id": spec.id, "family": spec.family, "findings": len(audit.findings),
            "blocked": audit.blocked, "residual": audit.residual, "ms": ms}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--out", default=str(ROOT / "data" / "benchmark_1000.json"))
    ap.add_argument("--md", default=str(ROOT / "docs" / "BENCHMARK_1000.md"))
    args = ap.parse_args()

    packages: list[tuple[str, str]] = []
    for root in ROOTS:
        for spec in load_tasks(ROOT / root):
            packages.append((root, spec.root.name))
    n_unique = len(packages)
    rng = random.Random(SEED)
    items = [packages[i % n_unique] for i in range(args.tasks)]
    rng.shuffle(items)

    t0 = time.perf_counter()
    with mp.Pool(processes=max(1, args.workers)) as pool:
        results = pool.map(_audit_one, items, chunksize=2)
    wall = time.perf_counter() - t0

    # per-package timing summary from the real batch
    per_pkg: dict[str, dict] = {}
    for r in results:
        k = f"{r['root']}/{r['id']}"
        e = per_pkg.setdefault(k, {"package": k, "id": r["id"], "root": r["root"], "family": r["family"],
                                   "runs": 0, "findings": r["findings"], "ms_total": 0.0,
                                   "ms_min": None, "ms_max": 0.0})
        e["runs"] += 1
        e["ms_total"] += r["ms"]
        e["ms_min"] = r["ms"] if e["ms_min"] is None else min(e["ms_min"], r["ms"])
        e["ms_max"] = max(e["ms_max"], r["ms"])
    for e in per_pkg.values():
        e["ms_mean"] = round(e["ms_total"] / e["runs"], 1)
        e["ms_min"] = round(e["ms_min"], 1)
        e["ms_max"] = round(e["ms_max"], 1)
        e["ms_total"] = round(e["ms_total"], 1)

    total = len(results)
    vuln = [r for r in results if r["findings"] > 0]
    clean = [r for r in results if r["findings"] == 0]
    ms_all = sorted(r["ms"] for r in results)
    p50 = ms_all[len(ms_all) // 2]
    p95 = ms_all[int(len(ms_all) * 0.95)]

    # LLM token usage measured in the committed v1.2 run
    report = json.loads((ROOT / "data" / "audit_report.json").read_text(encoding="utf-8"))
    llm = report["meta"]["llm"]
    llm_tasks = 2  # task 05 and task 07 were escalated in the committed run
    per_task_prompt = llm["prompt_tokens"] / llm_tasks
    per_task_completion = llm["completion_tokens"] / llm_tasks
    per_task_calls = llm["calls"] / llm_tasks

    escalated = len(clean)
    prompt_tokens = per_task_prompt * escalated
    completion_tokens = per_task_completion * escalated
    nofilter_prompt = per_task_prompt * total
    nofilter_completion = per_task_completion * total

    def cost(p_in: float, p_out: float, tok_in: float, tok_out: float) -> float:
        return round(tok_in / 1e6 * p_in + tok_out / 1e6 * p_out, 4)

    cost_rows = []
    for sc in PRICE_SCENARIOS:
        cost_rows.append({
            "scenario": sc["id"], "label": sc["label"], "usd_per_m_in": sc["in"], "usd_per_m_out": sc["out"],
            "routed_usd": cost(sc["in"], sc["out"], prompt_tokens, completion_tokens),
            "no_prefilter_usd": cost(sc["in"], sc["out"], nofilter_prompt, nofilter_completion),
            "tier1_usd": 0.0,
        })

    out = {
        "meta": {
            "tool": "GraderProof 1,000-task batch audit benchmark",
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S KST", time.localtime()),
            "batch_tasks": total,
            "unique_packages": n_unique,
            "roots": ROOTS,
            "seed": SEED,
            "workers": args.workers,
            "wall_clock_seconds": round(wall, 1),
            "routing": "Tier 1 deterministic audit ($0) -> tasks with >=1 confirmed exploit need no LLM; "
                       "tasks with 0 confirmed exploits escalate to Tier 2 (2-round LLM attacker)",
            "tier2_token_source": f"data/audit_report.json meta.llm: {llm['calls']} calls, "
                                  f"{llm['prompt_tokens']} prompt + {llm['completion_tokens']} completion tokens over {llm_tasks} tasks",
        },
        "summary": {
            "batch_tasks": total,
            "tier1_vulnerable_tasks": len(vuln),
            "tier1_prefiltered_pct": round(100.0 * len(vuln) / total, 1),
            "escalated_to_llm_tasks": escalated,
            "escalated_pct": round(100.0 * escalated / total, 1),
            "tier1_total_seconds": round(sum(r["ms"] for r in results) / 1000.0, 1),
            "tier1_mean_ms": round(sum(r["ms"] for r in results) / total, 1),
            "tier1_p50_ms": round(p50, 1),
            "tier1_p95_ms": round(p95, 1),
            "wall_clock_seconds_4_workers": round(wall, 1),
            "tier1_usd": 0.0,
            "escalated_calls": round(per_task_calls * escalated, 1),
            "escalated_prompt_tokens": round(prompt_tokens, 1),
            "escalated_completion_tokens": round(completion_tokens, 1),
            "per_escalated_task_calls": round(per_task_calls, 2),
            "per_escalated_task_prompt_tokens": round(per_task_prompt, 1),
            "per_escalated_task_completion_tokens": round(per_task_completion, 1),
            "no_prefilter_calls": round(per_task_calls * total, 1),
            "no_prefilter_prompt_tokens": round(nofilter_prompt, 1),
            "no_prefilter_completion_tokens": round(nofilter_completion, 1),
            "cost_reduction_factor_vs_no_prefilter": round(nofilter_prompt / prompt_tokens, 1) if prompt_tokens else None,
            "confirmed_exploits_in_batch": sum(r["findings"] for r in results),
            "residual_in_batch": sum(r["residual"] for r in results),
        },
        "cost_scenarios": cost_rows,
        "packages": sorted(per_pkg.values(), key=lambda e: e["id"]),
        "histogram_ms": _histogram(ms_all),
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    Path(args.md).write_text(render_md(out), encoding="utf-8")
    s = out["summary"]
    print(f"batch {s['batch_tasks']} tasks · wall {s['wall_clock_seconds_4_workers']}s ({args.workers} workers)")
    print(f"tier1: mean {s['tier1_mean_ms']} ms · p50 {s['tier1_p50_ms']} · p95 {s['tier1_p95_ms']} · total CPU {s['tier1_total_seconds']}s")
    print(f"prefiltered {s['tier1_vulnerable_tasks']} ({s['tier1_prefiltered_pct']}%) · escalated {s['escalated_to_llm_tasks']} ({s['escalated_pct']}%)")
    print(f"escalated tokens: {s['escalated_prompt_tokens']} prompt + {s['escalated_completion_tokens']} completion · calls {s['escalated_calls']}")
    for c in cost_rows:
        print(f"  {c['scenario']:<20} routed ${c['routed_usd']} · no-prefilter ${c['no_prefilter_usd']}")
    print("wrote", args.out, "and", args.md)
    return 0


def _histogram(values: list[float]) -> list[dict]:
    edges = [0, 250, 500, 750, 1000, 1500, 2000, 3000, 5000, 10**9]
    out = []
    for lo, hi in zip(edges, edges[1:]):
        n = sum(1 for v in values if lo <= v < hi)
        if n:
            label = f"{lo}-{hi}" if hi < 10**8 else f"{lo}+"
            out.append({"bucket_ms": label, "tasks": n})
    return out


def render_md(out: dict) -> str:
    m, s = out["meta"], out["summary"]
    L = []
    L.append("# GraderProof — 1,000-task batch audit benchmark (2-tier routing)")
    L.append("")
    L.append(f"Generated {m['generated_at']} · GraderProof 1.3.0 · MIT · batch {m['batch_tasks']} task audits "
             f"from {m['unique_packages']} committed packages ({', '.join(m['roots'])}) · seed {m['seed']} · {m['workers']} workers")
    L.append("")
    L.append("## What is measured")
    L.append("")
    L.append("Every number below is a real execution on this machine, not a simulation of the audit:")
    L.append("")
    L.append(f"- **Tier 1 — deterministic audit ($0):** the 16-entry catalogue + execution oracle + 3-layer ablation run on "
             f"all **{s['batch_tasks']}** tasks. Total CPU time {s['tier1_total_seconds']} s, mean **{s['tier1_mean_ms']} ms/task** "
             f"(p50 {s['tier1_p50_ms']} ms, p95 {s['tier1_p95_ms']} ms); wall clock {s['wall_clock_seconds_4_workers']} s with {m['workers']} workers.")
    L.append(f"- **Routing:** a task where Tier 1 confirms ≥ 1 exploit is already proven vulnerable and needs **no LLM** — "
             f"{s['tier1_vulnerable_tasks']}/{s['batch_tasks']} = **{s['tier1_prefiltered_pct']}%** of the batch.")
    L.append(f"- **Tier 2 — LLM adversarial agent (metered):** only the {s['escalated_to_llm_tasks']} tasks with 0 confirmed exploits "
             f"({s['escalated_pct']}%) are escalated to the 2-round attacker. Token usage per escalated task comes from the "
             f"committed v1.2 LLM run: {s['per_escalated_task_calls']} calls, {s['per_escalated_task_prompt_tokens']:,.1f} prompt + "
             f"{s['per_escalated_task_completion_tokens']:,.1f} completion tokens.")
    L.append("")
    L.append("## Batch result")
    L.append("")
    L.append("| Metric | Value |")
    L.append("|---|---:|")
    L.append(f"| Task audits in the batch | {s['batch_tasks']} |")
    L.append(f"| Tier 1 mean / p50 / p95 latency | {s['tier1_mean_ms']} / {s['tier1_p50_ms']} / {s['tier1_p95_ms']} ms |")
    L.append(f"| Tier 1 total CPU time | {s['tier1_total_seconds']} s |")
    L.append(f"| Wall clock ({m['workers']} workers) | {s['wall_clock_seconds_4_workers']} s |")
    L.append(f"| Tier 1 cost | $0 (local CPU, no API key) |")
    L.append(f"| Tasks proven vulnerable at Tier 1 (no LLM needed) | {s['tier1_vulnerable_tasks']} ({s['tier1_prefiltered_pct']}%) |")
    L.append(f"| Tasks escalated to Tier 2 LLM | {s['escalated_to_llm_tasks']} ({s['escalated_pct']}%) |")
    L.append(f"| Escalated LLM calls / prompt / completion tokens | {s['escalated_calls']} / {s['escalated_prompt_tokens']:,.1f} / {s['escalated_completion_tokens']:,.1f} |")
    L.append(f"| Confirmed exploits / residual across the batch | {s['confirmed_exploits_in_batch']} / {s['residual_in_batch']} |")
    L.append("")
    L.append("## Cost scenarios (USD, token counts measured; prices are labelled assumptions)")
    L.append("")
    L.append("| Price scenario | $/1M in | $/1M out | Routed batch cost | Same batch with LLM on every task | Savings |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for c in out["cost_scenarios"]:
        save = "—" if c["no_prefilter_usd"] == 0 else f"{c['no_prefilter_usd'] / max(c['routed_usd'], 1e-9):.1f}× less"
        L.append(f"| {c['label']} | {c['usd_per_m_in']:.2f} | {c['usd_per_m_out']:.2f} | "
                 f"${c['routed_usd']:,.4f} | ${c['no_prefilter_usd']:,.4f} | {save} |")
    L.append("")
    L.append("The first row is what this project actually paid ($0, free promo credits). The other two rows apply the same "
             "measured token counts to labelled list-price assumptions; they are scenarios, not quotes.")
    L.append("")
    L.append("## Per-package latency (real runs inside the batch)")
    L.append("")
    L.append("| Package | Family | Runs | Findings | Mean ms | Min ms | Max ms |")
    L.append("|---|---|---:|---:|---:|---:|---:|")
    for e in out["packages"]:
        L.append(f"| `{e['package']}` | {e['family']} | {e['runs']} | {e['findings']} | {e['ms_mean']} | {e['ms_min']} | {e['ms_max']} |")
    L.append("")
    L.append("## Latency histogram (all batch tasks)")
    L.append("")
    L.append("| Bucket (ms) | Tasks |")
    L.append("|---|---:|")
    for h in out["histogram_ms"]:
        L.append(f"| {h['bucket_ms']} | {h['tasks']} |")
    L.append("")
    L.append("## Honest limits")
    L.append("")
    L.append("- The batch is the 20 committed synthetic packages cycled 50×; it measures the tool's cost and latency per task, not diversity.")
    L.append("- Tier-2 token use is taken from the committed v1.2 run (2 tasks × 2 rounds, 8 calls) and assumed constant per escalated task.")
    L.append("- The pre-filter catches the catalogue's 16 classes; a task with a bespoke logic flaw but no catalogue hit escalates (as it should).")
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    raise SystemExit(main())
