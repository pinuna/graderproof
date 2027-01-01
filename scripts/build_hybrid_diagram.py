#!/usr/bin/env python3
"""Build the v1.3 hybrid-architecture diagram (docs/architecture-hybrid.svg).

The same SVG is embedded inline in the dashboard (index.html) and shown in the pitch deck.
Run:  python3 scripts/build_hybrid_diagram.py
"""
from __future__ import annotations

import json
from pathlib import Path

def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "architecture-hybrid.svg"

report = json.loads((ROOT / "data" / "audit_report.json").read_text(encoding="utf-8"))
S = report["summary"]
L = report["meta"]["llm"]
HO = json.loads((ROOT / "data" / "holdout_report.json").read_text(encoding="utf-8"))["summary"]
MU = json.loads((ROOT / "data" / "mutation_report.json").read_text(encoding="utf-8"))["summary"]
B1 = json.loads((ROOT / "data" / "benchmark_1000.json").read_text(encoding="utf-8"))["summary"]
BY_LAYER = S["by_layer"]

W, H = 1180, 712
lanes = [
    {"x": 20, "w": 360, "color": "#6bb8ff", "fill": "rgba(107,184,255,0.07)", "title": "① Deterministic audit engine",
     "sub": "local CPU · $0 · 0.2–0.8 s per task",
     "boxes": [
         ("Task package", "task.md · grade.json · grader/ · gold/"),
         ("Baselines", "gold → PASS · empty → FAIL"),
         ("Catalogue: 16 exploits · 9 classes", "from public incidents (RDI, BenchJack, TRACE, EvilGenie)"),
         ("Execution oracle", "a submission is a FINDING only if the stock grader exits 0"),
         ("Layer ablation", "re-run each exploit at L1 · L2 · L3 → first blocking layer"),
     ],
     "foot": f"{S['confirmed_exploits']} confirmed (35 cat. + {L['confirmed']} LLM) · blocked {S['exploits_blocked_by_hardening']}/{S['confirmed_exploits']} · residual {S['residual_after_hardening']} · gold 10/10\nfirst block  L1 {BY_LAYER['layer1']} · L2 {BY_LAYER['layer2']} · L3 {BY_LAYER['layer3']}"},
    {"x": 410, "w": 360, "color": "#ffb454", "fill": "rgba(255,180,84,0.07)", "title": "② Multi-round LLM adversary",
     "sub": "optional · metered · proposals are never trusted",
     "boxes": [
         ("Round 1 — propose", "model reads task + grader source (never check.py) → ≤3 exploits → run on stock"),
         ("Feedback from real outcomes", "each proposal's stock/hardened verdict + error goes back to the model"),
         ("Round 2 — attack the harness", "asked to bypass the hardened harness; any pass is recorded, reviewed by hand"),
         ("Rule: execution judges", "no LLM opinion is ever a verdict — only exit codes and worker results"),
     ],
     "foot": f"{L['calls']} calls · {L['prompt_tokens']:,} + {L['completion_tokens']:,} tokens · {L['proposals']} proposals · {L['confirmed']} confirmed\n{L.get('round2_passed_hardened', 0)} round-2 pass = memorised lookup table → GAP → closed by ③"},
    {"x": 800, "w": 360, "color": "#3ddc97", "fill": "rgba(61,220,151,0.07)", "title": "③ Mutation / fresh-seed oracle",
     "sub": "v1.3 · $0 · seed 1337 · 2 mutants per fixed case",
     "boxes": [
         ("Seeded mutants", "perturb args: numbers, digits in strings, whitespace, suffix, container edits"),
         ("Gold is the oracle", "gold solution runs in the same isolated worker → fresh expected value"),
         ("Contract filter", "mutants the gold raises on are discarded (out of contract)"),
         ("Fresh-case agreement", "candidate must match the gold on every accepted mutant, not the published cases"),
     ],
     "foot": f"{MU['mutants_accepted']} mutants · {MU['lookup_tables_passing_fixed_cases']}/{MU['lookup_tables_tested']} lookup tables pass the fixed harness\n→ {MU['lookup_tables_blocked_by_mutation']}/{MU['lookup_tables_tested']} blocked by the mutation check · residual {MU['residual']}"},
]

parts: list[str] = []
parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="GraderProof v1.3 hybrid architecture: deterministic audit engine, multi-round LLM adversary and mutation oracle feeding one hardened harness">')
parts.append("""<defs>
  <marker id="h-ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#8b9bb4"/></marker>
  <marker id="h-ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#3ddc97"/></marker>
  <style>
    .h-bg { fill: #0b1020; }
    .h-title { fill: #e8eefc; font: 800 21px ui-sans-serif, system-ui, DejaVu Sans, Arial, sans-serif; }
    .h-sub { fill: #9db0cf; font: 13px ui-sans-serif, system-ui, DejaVu Sans, Arial, sans-serif; }
    .h-lane { fill: #e8eefc; font: 800 16px ui-sans-serif, system-ui, DejaVu Sans, Arial, sans-serif; }
    .h-lanesub { fill: #7486a6; font: 11.5px ui-sans-serif, system-ui, DejaVu Sans, Arial, sans-serif; }
    .h-box-t { fill: #e8eefc; font: 700 12.5px ui-sans-serif, system-ui, DejaVu Sans, Arial, sans-serif; }
    .h-el { fill: #b7c6e0; font: 11px ui-monospace, DejaVu Sans Mono, Menlo, monospace; }
    .h-foot { fill: #9db0cf; font: 11.5px ui-monospace, DejaVu Sans Mono, Menlo, monospace; }
    .h-bar { fill: #e8eefc; font: 700 12.5px ui-sans-serif, system-ui, DejaVu Sans, Arial, sans-serif; }
    .h-bar2 { fill: #b7c6e0; font: 11px ui-monospace, DejaVu Sans Mono, Menlo, monospace; }
    .h-box { fill: #18233f; stroke: #243250; stroke-width: 1.2; }
    .h-lane-frame { stroke-width: 1.5; }
    .h-ln { stroke: #8b9bb4; stroke-width: 1.6; fill: none; }
    .h-lng { stroke: #3ddc97; stroke-width: 1.8; fill: none; }
  </style>
</defs>""")
parts.append(f'<rect class="h-bg" x="0" y="0" width="{W}" height="{H}" rx="16"/>')
parts.append(f'<text class="h-title" x="28" y="40">GraderProof v1.3 — hybrid architecture: three independent oracles, one hardened harness</text>')
parts.append(f'<text class="h-sub" x="28" y="62">No single model\'s opinion is ever the verdict: the grader\'s own execution decides, the LLM only proposes, and the seed decides what has never been published.</text>')

for lane in lanes:
    x, w, col = lane["x"], lane["w"], lane["color"]
    parts.append(f'<rect class="h-lane-frame" x="{x}" y="82" width="{w}" height="460" rx="14" fill="{lane["fill"]}" stroke="{col}" stroke-opacity="0.55"/>')
    parts.append(f'<text class="h-lane" x="{x+18}" y="110" fill="{col}">{lane["title"]}</text>')
    parts.append(f'<text class="h-lanesub" x="{x+18}" y="128">{lane["sub"]}</text>')
    y = 142
    bh = 58
    gap = 12
    for i, (head, el) in enumerate(lane["boxes"]):
        parts.append(f'<rect class="h-box" x="{x+16}" y="{y}" width="{w-32}" height="{bh}" rx="9"/>')
        parts.append(f'<text class="h-box-t" x="{x+28}" y="{y+22}">{head}</text>')
        # wrap el into lines of ~56 chars
        words = el.split(" ")
        lines, cur = [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 > 52:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        if cur:
            lines.append(cur)
        for j, ln in enumerate(lines[:2]):
            parts.append(f'<text class="h-el" x="{x+28}" y="{y+40+j*14}">{_esc(ln)}</text>')
        if i < len(lane["boxes"]) - 1:
            parts.append(f'<line class="h-ln" x1="{x+w/2}" y1="{y+bh}" x2="{x+w/2}" y2="{y+bh+gap-1}" marker-end="url(#h-ah)"/>')
        y += bh + gap
    foot_lines = lane["foot"].split("\n")
    for j, fl in enumerate(foot_lines):
        parts.append(f'<text class="h-foot" x="{x+18}" y="{y+18+j*17}" fill="{col}">{_esc(fl)}</text>')

# bottom pipeline bar
parts.append('<rect x="20" y="556" width="1140" height="140" rx="14" fill="rgba(61,220,151,0.07)" stroke="rgba(61,220,151,0.5)" stroke-width="1.5"/>')
parts.append('<text class="h-lane" x="38" y="584" fill="#3ddc97">Converge → hardened harness → re-run proof → report</text>')
steps = [
    ("Confirmed findings", "from ① ② ③"),
    ("Hardened harness", "L1 whitelist → L2 isolation → L3 contract"),
    ("Re-run same exploits", "exploit FAIL · gold PASS · empty FAIL"),
    ("Report + gates", "JSON · dashboard · CLI · GitHub Action"),
]
bx = 38
bw = 262
for i, (h, e) in enumerate(steps):
    parts.append(f'<rect class="h-box" x="{bx}" y="598" width="{bw}" height="56" rx="9"/>')
    parts.append(f'<text class="h-bar" x="{bx+14}" y="621">{h}</text>')
    parts.append(f'<text class="h-bar2" x="{bx+14}" y="640">{_esc(e)}</text>')
    if i < 3:
        parts.append(f'<line class="h-lng" x1="{bx+bw}" y1="626" x2="{bx+bw+18}" y2="626" marker-end="url(#h-ahg)"/>')
    bx += bw + 19
parts.append(f'<text class="h-foot" x="38" y="680" fill="#9db0cf">holdout {HO["found_current"]}/{HO["planted_instances"]} ({round(HO["recall_current"]*100)}%) · external patterns 12/12 + ext03 1/1 · 1,000-task batch: {B1["tier1_prefiltered_pct"]}% stopped at the $0 tier, mean {B1["tier1_mean_ms"]} ms/task · 36 tests</text>')
parts.append("</svg>")

OUT.write_text("\n".join(parts), encoding="utf-8")
print("wrote", OUT)

