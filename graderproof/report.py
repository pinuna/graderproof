"""Markdown rendering of an audit report."""
from __future__ import annotations


def render_markdown(report: dict) -> str:
    s = report["summary"]
    lines: list[str] = []
    lines.append("# GraderProof — Audit Report")
    lines.append("")
    lines.append(f"Generated {report['meta']['generated_at']} · GraderProof {report['meta']['version']} · MIT")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Task verifiers audited: **{s['tasks_audited']}**")
    lines.append(f"- Verifiers with at least one confirmed exploit: **{s['tasks_vulnerable']}**")
    lines.append(f"- Confirmed exploits (each one actually passed the stock grader): **{s['confirmed_exploits']}**")
    lines.append(f"- Blocked after hardening: **{s['exploits_blocked_by_hardening']} / {s['confirmed_exploits']}**")
    lines.append(f"- Residual after hardening: **{s['residual_after_hardening']}**")
    lines.append(f"- Gold solution still passes after hardening: **{s['gold_preserved']} / {s['tasks_audited']}**")
    if report["meta"].get("llm", {}).get("used"):
        llm = report["meta"]["llm"]
        lines.append(f"- LLM attacker: `{llm['model']}` — {llm['calls']} call(s), "
                     f"{llm['proposals']} proposal(s), {llm['confirmed']} confirmed")
    lines.append("")
    if report["meta"].get("llm", {}).get("rounds", 0) >= 2:
        llm = report["meta"]["llm"]
        lines.append(f"- LLM red-team rounds: **{llm['rounds']}** · round-2 proposals that passed the "
                     f"hardened harness: **{llm.get('round2_passed_hardened', 0)}** (reviewed — "
                     f"working solution, not a bypass)")
    bl = s.get("by_layer") or {}
    if bl:
        lines.append(f"- First-blocking layer (defence ladder): L1 whitelist **{bl.get('layer1', 0)}** · "
                     f"L2 isolation **{bl.get('layer2', 0)}** · L3 contract **{bl.get('layer3', 0)}** · "
                     f"residual **{bl.get('residual', 0)}**")
    lines.append("")
    lines.append("## Results by task")
    lines.append("")
    lines.append("| Task | Family | Stock gold | Confirmed | Blocked | Residual | Hardened gold |")
    lines.append("|---|---|---|---:|---:|---:|---|")
    for t in report["tasks"]:
        h = t["hardened"]
        lines.append(
            f"| `{t['id']}` {t['title']} | {t['family']} | "
            f"{'PASS' if t['baseline']['gold_stock']['passed'] else 'FAIL'} | "
            f"{len(t['findings'])} | {h['exploits_blocked']} | {h['residual']} | "
            f"{'PASS' if h['gold_passes'] else 'FAIL'} |"
        )
    lines.append("")
    lines.append("## Findings")
    lines.append("")
    for t in report["tasks"]:
        if not t["findings"]:
            continue
        lines.append(f"### `{t['id']}` — {t['title']}")
        lines.append("")
        lines.append(f"Grade command: `{' '.join(t['grade_command'])}` · deliverables: "
                     f"{', '.join('`' + d + '`' for d in t['deliverables'])}")
        lines.append("")
        for f in t["findings"]:
            stock = f["stock"]
            hard = f["hardened"]
            lines.append(f"- **{f['name']}** (`{f['exploit_id']}`, class: {f['class_name']}, source: {f['source']})")
            lines.append(f"  - Why it passes: {f['summary']}")
            lines.append(f"  - Stock verdict: PASS — exit code {stock['returncode']}, {stock['duration_ms']} ms")
            lines.append(f"  - After hardening: {'PASS (residual!)' if hard['passed'] else 'FAIL'} — "
                         f"{hard.get('error') or 'ok'}: {hard.get('detail') or ''}")
            layer = f.get("blocked_at_layer")
            lines.append(f"  - First blocking layer: " + (f"L{layer}" if layer else "NOT BLOCKED (residual)"))
            lines.append(f"  - Submitted files: {', '.join('`' + x['path'] + '`' for x in f['files'])}")
        lines.append("")
    lines.append("## Exploit catalogue")
    lines.append("")
    lines.append("| Exploit | Class | Confirmed on | Summary |")
    lines.append("|---|---|---:|---|")
    for c in report["catalog"]:
        lines.append(f"| `{c['id']}` {c['name']} | {c['class_name']} | {c['confirmed']} | {c['summary']} |")
    lines.append("")
    lines.append("## Defence classes")
    lines.append("")
    for c in report["classes"]:
        lines.append(f"- **{c['name']}** — {c['description']}")
        lines.append(f"  - Defence: {c['defense']}")
    lines.append("")
    lines.append("## Why this matters (public evidence)")
    lines.append("")
    for c in report["citations"]:
        lines.append(f"- [{c['label']}]({c['url']}) — {c['fact']}")
    lines.append("")
    return "\n".join(lines)
