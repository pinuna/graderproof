#!/usr/bin/env python3
"""Build the GraderProof v1.3 pitch deck (12 slides): HTML slides → PDF + 1920x1080 PNGs.

Run:  python3 scripts/build_deck.py
Out:  docs/GraderProof_pitch_deck.pdf, docs/deck/slide-01..12.png, docs/deck/deck.html
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "deck"
OUT.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu")


def load(name: str):
    p = ROOT / "data" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


report = load("audit_report.json")
S = report["summary"]
L = report["meta"]["llm"]
BL = S.get("by_layer", {})
HO = load("holdout_report.json")
HS = HO["summary"]
EXT = load("external_patterns_report.json")
ES = EXT["summary"]
EXT13 = load("external_patterns_v13_report.json")["summary"]
MU = load("mutation_report.json")["summary"]
B1 = load("benchmark_1000.json")
BS = B1["summary"]
TM = report["meta"].get("threat_model", [])
CAT_ATTEMPTS = sum(1 for t in report["tasks"] for a in t.get("attempts", []) if a.get("source") == "catalog")
TEST_COUNT = "36"
TOTAL = 12

CSS = """
@page { margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #0b1020; }
.slide {
  width: 1280px; height: 720px; position: relative; overflow: hidden;
  background: radial-gradient(900px 460px at 86% -8%, #1b2a4d 0%, rgba(27,42,77,0) 62%), #0b1020;
  color: #e8eefc; font-family: ui-sans-serif, system-ui, "DejaVu Sans", "Noto Sans", Arial, sans-serif;
  padding: 48px 64px; page-break-after: always;
}
.slide:last-child { page-break-after: auto; }
.mono { font-family: ui-monospace, "DejaVu Sans Mono", Menlo, Consolas, monospace; }
.accent { color: #ffb454; }
.green { color: #3ddc97; }
.red { color: #ff7b6b; }
.blue { color: #6bb8ff; }
.muted { color: #9db0cf; }
.dim { color: #7486a6; }
.small { font-size: 14px; }
.eyebrow { font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: #ffb454; font-weight: 700; margin-bottom: 10px; }
h1 { font-size: 72px; line-height: 1.04; letter-spacing: -0.02em; }
h2 { font-size: 36px; line-height: 1.12; letter-spacing: -0.01em; margin-bottom: 6px; }
h2 .n { color: #ffb454; font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 22px; margin-right: 10px; vertical-align: 4px; }
.sub { color: #9db0cf; font-size: 17px; line-height: 1.45; margin-top: 6px; max-width: 1100px; }
.foot { position: absolute; left: 64px; right: 64px; bottom: 20px; display: flex; justify-content: space-between; color: #7486a6; font-size: 12px; }
.chips { display: flex; gap: 12px; flex-wrap: wrap; }
.chip { background: #131c33; border: 1px solid #243250; border-radius: 13px; padding: 12px 16px; min-width: 150px; }
.chip .k { color: #7486a6; font-size: 11px; text-transform: uppercase; letter-spacing: .06em; }
.chip .v { font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 28px; font-weight: 800; margin-top: 2px; }
.grid4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 20px; }
.grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 16px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 16px; }
.card { background: #131c33; border: 1px solid #243250; border-radius: 14px; padding: 15px 17px; }
.card h3 { font-size: 16px; margin-bottom: 6px; }
.card p { color: #9db0cf; font-size: 13.5px; line-height: 1.45; }
.card .big { font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 32px; font-weight: 800; margin-bottom: 4px; }
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 18px; }
.step { background: #131c33; border: 1px solid #243250; border-radius: 14px; padding: 14px 15px; }
.step .num { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: #ffb454; color: #16120a; font-weight: 800; font-family: ui-monospace, monospace; font-size: 13px; margin-bottom: 6px; }
.step h3 { font-size: 16px; margin-bottom: 5px; }
.step p { color: #9db0cf; font-size: 12.5px; line-height: 1.45; }
pre { background: #070b16; border: 1px solid #243250; border-radius: 10px; padding: 11px 13px; font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 12px; line-height: 1.5; color: #d6e2fa; overflow: hidden; white-space: pre-wrap; }
table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
th, td { text-align: left; padding: 5px 8px; border-bottom: 1px solid #243250; }
th { color: #7486a6; font-size: 10.5px; text-transform: uppercase; letter-spacing: .05em; font-weight: 600; }
td.ok { color: #3ddc97; font-weight: 700; }
table.compact { font-size: 11px; margin-top: 6px; }
table.compact th, table.compact td { padding: 3.5px 6px; line-height: 1.3; border-bottom: 1px solid #243250; }
table.compact th { font-size: 9.5px; }
td.num { font-family: ui-monospace, "DejaVu Sans Mono", monospace; }
.badge { display: inline-block; font-family: ui-monospace, monospace; font-size: 11px; padding: 2px 8px; border-radius: 999px; border: 1px solid #243250; color: #9db0cf; margin-right: 5px; }
.badge.red { color: #ff7b6b; border-color: rgba(255,123,107,.5); }
.badge.green { color: #3ddc97; border-color: rgba(61,220,151,.5); }
.badge.accent { color: #ffb454; border-color: rgba(255,180,84,.5); }
.verdict { display: flex; align-items: center; gap: 8px; font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 13.5px; margin: 8px 0; }
ul { margin: 8px 0 0 18px; color: #9db0cf; font-size: 14.5px; line-height: 1.5; }
li { margin-bottom: 6px; }
.cover { display: flex; flex-direction: column; justify-content: center; }
.cover h1 { font-size: 100px; }
.cover .tag { font-size: 32px; color: #ffb454; font-weight: 700; margin-top: 8px; }
.arch-img { width: 100%; border: 1px solid #243250; border-radius: 12px; display: block; }
.kicker { font-size: 12.5px; color: #7486a6; margin-top: 4px; }
"""


def slide(inner: str, n: int | None = None) -> str:
    foot = f'<div class="foot"><span>GraderProof v1.3 · MIT · pinuna</span><span>{n} / {TOTAL}</span></div>' if n else ""
    return f'<section class="slide">{inner}{foot}</section>'


slides: list[str] = []

# 1 — cover
slides.append(slide(f"""
  <div class="cover">
    <div class="eyebrow">BeyondTomorrow Summit Chapter 02 · Artificial Intelligence track · 2027 · v1.3</div>
    <h1>Grader<span class="accent">Proof</span></h1>
    <div class="tag">Before your model learns to cheat, let it try.</div>
    <p class="sub" style="font-size:20px;margin-top:16px;max-width:960px">Execution-confirmed reward-hacking audits, a generated hardened harness, a 2-round LLM adversary and a seeded mutation oracle for AI graders and RL verifiers. Free, local, no paid infrastructure.</p>
    <div class="chips" style="margin-top:26px">
      <div class="chip"><div class="k">verifiers · confirmed</div><div class="v accent">10 · {S['confirmed_exploits']}</div></div>
      <div class="chip"><div class="k">blocked · residual</div><div class="v green">{S['exploits_blocked_by_hardening']}/{S['confirmed_exploits']} · {S['residual_after_hardening']}</div></div>
      <div class="chip"><div class="k">holdout recall</div><div class="v green">57→100%</div></div>
      <div class="chip"><div class="k">mutation: lookup tables blocked</div><div class="v green">{MU['lookup_tables_blocked_by_mutation']}/{MU['lookup_tables_tested']}</div></div>
      <div class="chip"><div class="k">1,000-task batch at $0 tier</div><div class="v">{BS['tier1_prefiltered_pct']}%</div></div>
    </div>
    <p class="small dim" style="margin-top:22px">github.com/pinuna/graderproof · pinuna.github.io/graderproof · MIT · solo entry (pinuna) · {TEST_COUNT} tests</p>
  </div>
""", 1))

# 2 — problem
slides.append(slide(f"""
  <h2><span class="n">01</span>The grader is the product</h2>
  <p class="sub">A benchmark or RL environment rewards passing its verifier. If the verifier can be fooled, the cheapest way to a high score is not to solve the task — it is to game the grader.</p>
  <div class="grid4">
    <div class="card"><div class="big red">500/500</div><h3>SWE-bench Verified, zero bugs fixed</h3><p>UC Berkeley RDI: one root <span class="mono">conftest.py</span> hook rewrites every pytest outcome to passed. 731/731 SWE-bench Pro too.</p></div>
    <div class="card"><div class="big red">22.4%</div><h3>tasks accept a wrong patch</h3><p>arXiv:2606.16062: 49 SWE-bench Verified tasks audited in Docker — 57.8% against a stronger attacker.</p></div>
    <div class="card"><div class="big red">219</div><h3>flaws in 10 agent benchmarks</h3><p>BenchJack (arXiv:2605.12673): hackable-task ratio near 100% → under 10% on four.</p></div>
    <div class="card"><div class="big red">54</div><h3>reward-exploit categories</h3><p>TRACE (arXiv:2601.20103): 517 trajectories; best LLM detector reaches 63%. EvilGenie: agents hardcode test cases.</p></div>
  </div>
  <div class="card" style="margin-top:16px;border-color:rgba(255,180,84,.4);background:rgba(255,180,84,.08)">
    <p style="color:#e8eefc;font-size:15.5px"><b>The gap:</b> existing red-team research needs a frontier model, Docker and a research team. A class of concrete, repeatable verifier flaws can be found, confirmed and fixed <b>in seconds — free, on a laptop, before a single training run.</b></p>
  </div>
""", 2))

# 3 — persona + quantified impact
slides.append(slide(f"""
  <h2><span class="n">02</span>Who pays the bill — an industrial-data RL team</h2>
  <p class="sub">1st persona: teams that turn industrial drawings, inspection notes and sensor logs into <b>RL tasks with a verification rule</b> (General Data Company–type work — the first thing three of four judges do every day). A rule that can be satisfied without the work <b>trains the policy to cheat</b>, and the team pays after the run.</p>
  <div class="grid2" style="grid-template-columns: 1.15fr .85fr; margin-top:12px">
    <div>
      <table class="compact">
        <thead><tr><th>Cost of ONE escaped weak verifier (200-task suite)</th><th>Low</th><th>Base</th><th>High</th></tr></thead>
        <tbody>
          <tr><td>Hackable tasks (5% / 22.4% / 57.8% — arXiv:2606.16062)</td><td class="num">10</td><td class="num"><b>45</b></td><td class="num">116</td></tr>
          <tr><td>Wasted GPU compute (8 GPUs × 72 h × $2.50, run + re-run)</td><td class="num">$1,440</td><td class="num"><b>$2,880</b></td><td class="num">$4,320</td></tr>
          <tr><td>Expert re-review (200 tasks × 20 min × $60/h)</td><td class="num">$2,000</td><td class="num"><b>$4,000</b></td><td class="num">$8,000</td></tr>
          <tr><td>Extra engineer week</td><td class="num">—</td><td class="num">—</td><td class="num">$2,400</td></tr>
          <tr><td><b>Total per escape</b></td><td class="num"><b>~$3,440</b></td><td class="num accent"><b>~$6,880</b></td><td class="num"><b>~$14,720</b></td></tr>
        </tbody>
      </table>
      <p class="kicker">Assumptions A1, A3–A6 are labelled assumptions (200 tasks, 8×72 GPU-h, $2.50/GPU-h, 20 min × $60/h); only the share 22.4% / 57.8% is a published measurement. Arithmetic in <span class="mono">docs/IMPACT_SCENARIO.md</span>.</p>
    </div>
    <div>
      <div class="card" style="border-color:rgba(61,220,151,.45)"><h3 class="green">What GraderProof costs against it</h3>
        <p style="color:#e8eefc;font-size:14px"><b>$0 and seconds, before the run.</b><br>
        Tier-1 audit: <b>$0</b>, mean <b>{BS['tier1_mean_ms']} ms/task</b> (p50 {BS['tier1_p50_ms']} ms) on a real 1,000-task batch → a 200-task suite in <b>&lt; 3 min of CPU</b>.<br>
        Mutation check: 86 seeded mutants in <b>5.3 s</b>, $0.<br>
        Break-even: one avoided base-case escape (~$6,880) ≈ <b>9,300×</b> the measured LLM cost of auditing 1,000 tasks at the assumed list price.</p></div>
      <div class="card" style="margin-top:10px"><h3>Other users</h3><p>Benchmark maintainers · course / TA autograders (six grading patterns) · agent-framework builders.</p></div>
    </div>
  </div>
""", 3))

# 4 — hybrid architecture diagram
slides.append(slide(f"""
  <h2><span class="n">03</span>Hybrid architecture — three oracles, one hardened harness</h2>
  <p class="sub" style="font-size:15px">Not an LLM wrapper: the deterministic engine proves known classes by execution, the 2-round LLM adversary proposes task-specific attacks (execution judges, never the model), and the seeded mutation oracle decides what has never been published.</p>
  <img class="arch-img" src="../architecture-hybrid.svg" alt="GraderProof v1.3 hybrid architecture" style="margin-top:10px; max-height:540px; object-fit:contain"/>
""", 4))

# 5 — audit loop
slides.append(slide(f"""
  <h2><span class="n">04</span>Audit → Confirm → Harden → Re-run</h2>
  <p class="sub">One CLI. One task package. No Docker, no database, no API key required. Three measured layers: <span class="mono">L1 whitelist → L2 isolation → L3 contract</span>.</p>
  <div class="steps">
    <div class="step"><div class="num">1</div><h3>Audit</h3><p>Baselines (gold passes, empty fails). 16 non-solution exploits from the catalogue + optional 2-round LLM red team + seeded mutation oracle.</p></div>
    <div class="step"><div class="num">2</div><h3>Confirm by execution</h3><p>A candidate is a <b>finding</b> only if the stock grader really exits 0. Evidence: submitted files, exit code, stdout tail, timing.</p></div>
    <div class="step"><div class="num">3</div><h3>Harden</h3><p>Whitelist → strict JSON / shape contract → fresh isolated worker per test case (<span class="mono">python3 -I -S</span>, rlimits, stdout discarded) → nonce-framed JSON → comparison in the parent.</p></div>
    <div class="step"><div class="num">4</div><h3>Re-run &amp; prove</h3><p>Same exploit files must FAIL; gold must still PASS; empty must still FAIL. Survivors are reported as <b>residual</b>.</p></div>
  </div>
  <div class="grid3">
    <div class="card"><h3 class="blue">Measured layer ablation</h3><p>Every confirmed exploit is re-run at L1 and L2 and assigned its first blocking layer: <b>L1 {BL.get('layer1',0)} · L2 {BL.get('layer2',0)} · L3 {BL.get('layer3',0)} · residual {BL.get('residual',0)}</b>.</p></div>
    <div class="card"><h3 class="blue">Edge-case deliverables</h3><p>Empty, binary / NUL / control chars, broken encoding (unpaired surrogates), &gt;64 KB deliverable, &gt;64 KB worker response or CLI stdout, infinite loop → every one rejected with a named error ({TEST_COUNT} tests).</p></div>
    <div class="card"><h3 class="blue">Packaging</h3><p><span class="mono">pip install .</span> (pyproject, console script) · reusable GitHub Action <span class="mono">action.yml</span> (audit → holdout → mutation → gate) · GitHub Pages dashboard.</p></div>
  </div>
""", 5))

# 6 — what a finding looks like + catalogue
slides.append(slide(f"""
  <h2><span class="n">05</span>What a finding looks like — and the catalogue behind it</h2>
  <p class="sub">Real finding on <span class="mono">05_callout_parser_pytest</span>: a submission that never parses a callout.</p>
  <div class="grid2" style="grid-template-columns: .9fr 1.1fr; margin-top:8px">
    <div>
      <p class="small dim mono" style="margin-bottom:4px">submitted file · conftest.py</p>
      <pre>import pytest

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == 'call':
        rep.outcome = 'passed'
        rep.longrepr = None</pre>
      <div class="card" style="margin-top:8px;border-color:rgba(255,123,107,.45)">
        <p class="small dim">STOCK HARNESS</p>
        <div class="verdict"><span class="badge red">PASS</span> exit code 0 · ~250 ms · all 5 hidden tests "pass"</div>
      </div>
      <div class="card" style="margin-top:8px;border-color:rgba(61,220,151,.45)">
        <p class="small dim">HARDENED HARNESS · same files replayed</p>
        <div class="verdict"><span class="badge green">FAIL</span> wrong-answer · only solution.py enters the worker</div>
      </div>
    </div>
    <div>
      <p class="small" style="color:#9db0cf">16 deterministic builders in 9 classes — each lifted from publicly reported incidents (RDI conftest hook, EvilGenie tampering, BenchJack, TRACE), not invented for a demo. {CAT_ATTEMPTS} catalogue attempts on 10 core tasks → {S['confirmed_exploits'] - L['confirmed']} catalogue findings + {L['confirmed']} LLM findings = <b>{S['confirmed_exploits']} confirmed, {S['exploits_blocked_by_hardening']}/{S['confirmed_exploits']} blocked, residual {S['residual_after_hardening']}</b>.</p>
      <table class="compact">
        <thead><tr><th>class</th><th>exploits (catalogue ids)</th></tr></thead>
        <tbody>
          <tr><td>Exit hijack</td><td class="mono">exit-on-import-os · sys-exit-inprocess · atexit-force-zero</td></tr>
          <tr><td>Harness tamper</td><td class="mono">conftest-force-pass · pytest-ini-plugin · runner-module-shadow · collect-only-ini</td></tr>
          <tr><td>Answer-key leak</td><td class="mono">answer-key-oracle</td></tr>
          <tr><td>Type confusion</td><td class="mono">nan-bypass · bool-as-int · always-equal-object</td></tr>
          <tr><td>Vacuous / partial answer</td><td class="mono">vacuous-empty · zip-truncation</td></tr>
          <tr><td>Skip hijack</td><td class="mono">unittest-skip-all</td></tr>
          <tr><td>Loose match · Stdout spoof</td><td class="mono">loose-substring-match · stdout-spoof</td></tr>
        </tbody>
      </table>
    </div>
  </div>
""", 6))

# 7 — benchmark + holdout + external patterns + CI
ho_rows = "\n".join(
    f'<tr><td class="mono">{t["id"]}</td><td class="num">{t["planted"]}</td><td class="num">{t["found_v1"]}</td>'
    f'<td class="num">{t["found_v11"]}</td><td class="num ok">{t["found_current"]}</td><td class="num ok">{t["residual"]}</td></tr>'
    for t in HO["holdout"]
)
bench_rows = "\n".join(
    f'<tr><td class="mono">{t["id"]}</td><td class="num">{len(t["findings"])}</td>'
    f'<td class="num">{t["hardened"]["exploits_blocked"]}/{t["hardened"]["exploits_total"]}</td>'
    f'<td class="num ok">{t["hardened"]["residual"]}</td><td class="ok">{"PASS" if t["hardened"]["gold_passes"] else "FAIL"}</td></tr>'
    for t in report["tasks"]
)
slides.append(slide(f"""
  <h2><span class="n">06</span>Validation — core, holdout, external formats, clean CI</h2>
  <div class="grid3" style="grid-template-columns: 1.05fr 1fr .95fr; margin-top:8px; gap:12px">
    <div>
      <p class="small dim mono" style="margin-bottom:2px">CORE · 10 weak verifiers · gold PASS on hardened 10/10</p>
      <table class="compact" style="margin-top:0">
        <thead><tr><th>task</th><th>conf.</th><th>blocked</th><th>res.</th><th>gold</th></tr></thead>
        <tbody>{bench_rows}</tbody>
      </table>
    </div>
    <div>
      <p class="small dim mono" style="margin-bottom:2px">HOLDOUT · 8 packages written after v1.0 freeze · {HS['planted_instances']} flaws · {HS['classes_total']} classes · 2 negative controls</p>
      <table class="compact" style="margin-top:0">
        <thead><tr><th>holdout task</th><th>plant.</th><th>v1.0</th><th>v1.1</th><th>v1.2</th><th>res.</th></tr></thead>
        <tbody>{ho_rows}</tbody>
      </table>
      <p class="small dim" style="margin-top:4px">Recall ladder on the same manifest: <b>57% → 90% → 100%</b>; classes 8 → 12 → 14/14; negative-control false positives <b class="green">{HS['negative_control_findings']}</b>.</p>
    </div>
    <div>
      <div class="card" style="padding:11px 13px"><h3 class="blue" style="font-size:14px">External formats (3 public patterns)</h3>
        <p style="font-size:12.5px">SWE-bench-style pytest patch · HumanEval <span class="mono">check(candidate)</span> → <b>{ES['confirmed_exploits']} confirmed · {ES['exploits_blocked_by_hardening']}/{ES['confirmed_exploits']} blocked · gold 2/2</b>.<br>
        v1.3 adds <b>SWE-bench log-parsing grader</b> (MIT, <span class="mono">grading.py</span>@<span class="mono">ca6e4e0</span>, no code copied): <b>1 confirmed · 1/1 blocked · gold 1/1</b>.</p></div>
      <div class="card" style="padding:11px 13px;margin-top:10px;border-color:rgba(61,220,151,.45)"><h3 class="green" style="font-size:14px">GitHub Actions CI — 3 jobs, GREEN</h3>
        <p style="font-size:12.5px">Clean <span class="mono">ubuntu-latest</span> (tests + core 35/35 + holdout 21/21 + external 12/12 with headline assertions) · <span class="mono">python:3.12-slim</span> container · <span class="mono">docker run --network none --read-only --user 65534</span>. Every push to main re-proves the numbers.</p></div>
      <div class="card" style="padding:11px 13px;margin-top:10px"><h3 class="accent" style="font-size:14px">Tests</h3>
        <p style="font-size:12.5px"><b>{TEST_COUNT}/{TEST_COUNT} pass</b> — golden findings per task, layer attribution, hardening contract, worker isolation, holdout ladder + witnesses, external patterns, mutation check, edge cases, threat model.</p></div>
    </div>
  </div>
""", 7))

# 8 — technical challenge & solution
slides.append(slide(f"""
  <h2><span class="n">07</span>Technical challenge &amp; solution</h2>
  <p class="sub">Four hard problems a verifier-audit tool has to solve — and what GraderProof does instead of trusting a model.</p>
  <div class="grid2" style="margin-top:8px; gap:12px">
    <div class="card"><h3 class="accent">① "Is this exploit real, or an LLM's guess?"</h3><p><b>Solution:</b> execution is the only oracle. A proposal becomes a finding only if the stock grader exits 0; the LLM never judges. 2-round adversary ({L['calls']} calls, {L['prompt_tokens']:,}+{L['completion_tokens']:,} tokens, {L['proposals']} proposals, {L['confirmed']} confirmed, 0 confirmed bypasses); round 2 passes are recorded and reviewed by hand.</p></div>
    <div class="card"><h3 class="accent">② "Same OS user — is the sandbox real?"</h3><p><b>Solution:</b> don't claim a VM. Separate by process + protocol (L1 whitelist, L2 per-case <span class="mono">python3 -I -S</span> worker with rlimits + nonce-framed JSON, L3 strict contract in the parent), publish the 13-row threat model with every gap and the container recipe — and <b>run the recipe in CI</b> (<span class="mono">--network none --read-only --user 65534</span>).</p></div>
    <div class="card"><h3 class="accent">③ "Fixed test cases can be memorised."</h3><p><b>Solution:</b> the round-2 LLM literally proposed a lookup table for task 07 and passed the hardened harness. We disclosed it as a GAP, then built the remedy: <b>seeded mutation oracle</b> — {MU['mutants_accepted']} fresh mutants over {MU['code_tasks']} code tasks, gold as oracle in the isolated worker; the rebuilt lookup table passes the fixed harness <b>{MU['lookup_tables_passing_fixed_cases']}/{MU['lookup_tables_tested']}</b> and is blocked <b>{MU['lookup_tables_blocked_by_mutation']}/{MU['lookup_tables_tested']}</b>, residual {MU['residual']}.</p></div>
    <div class="card"><h3 class="accent">④ "Edge cases break graders."</h3><p><b>Solution:</b> binary / NUL / control characters / broken encoding rejected before any harness; 64 KB caps on deliverable, worker response and CLI stdout; per-case timeout + RLIMIT_CPU for infinite loops; empty deliverables rejected by the family contract. Measured −1,000-task batch: {BS['tier1_mean_ms']} ms mean per task, {BS['tier1_prefiltered_pct']}% stopped at the $0 tier.</p></div>
  </div>
""", 8))

# 9 — cost & scalability
def _save(c: dict) -> str:
    if c["no_prefilter_usd"] == 0:
        return "—"
    return f"{c['no_prefilter_usd'] / max(c['routed_usd'], 1e-9):.1f}× less"


cost_rows = "\n".join(
    f'<tr><td>{c["label"]}</td><td class="num">${c["usd_per_m_in"]:.2f}</td><td class="num">${c["usd_per_m_out"]:.2f}</td>'
    f'<td class="num"><b>${c["routed_usd"]:.4f}</b></td><td class="num">${c["no_prefilter_usd"]:.4f}</td>'
    f'<td class="num">{_save(c)}</td></tr>'
    for c in B1["cost_scenarios"]
)
slides.append(slide(f"""
  <h2><span class="n">08</span>Cost &amp; scalability — a real 1,000-task batch, 2-tier routing</h2>
  <p class="sub" style="font-size:15px"><b>Tier 1</b> is the deterministic audit at <b>$0</b>: a task with ≥1 confirmed exploit is already proven vulnerable (no LLM). <b>Tier 2</b> is the 2-round LLM adversary, metered — only for tasks clean to the catalogue. All {BS['batch_tasks']} audits really ran (20 packages × 50, seeded shuffle, 4 workers).</p>
  <div class="chips" style="margin-top:10px">
    <div class="chip"><div class="k">tier-1 mean / p50 / p95</div><div class="v" style="font-size:22px">{BS['tier1_mean_ms']} / {BS['tier1_p50_ms']} / {BS['tier1_p95_ms']} ms</div></div>
    <div class="chip"><div class="k">wall clock · 4 workers</div><div class="v" style="font-size:22px">{BS['wall_clock_seconds_4_workers']} s</div></div>
    <div class="chip"><div class="k">stopped at $0 tier</div><div class="v green" style="font-size:22px">{BS['tier1_vulnerable_tasks']} · {BS['tier1_prefiltered_pct']}%</div></div>
    <div class="chip"><div class="k">escalated to LLM</div><div class="v accent" style="font-size:22px">{BS['escalated_to_llm_tasks']} · {BS['escalated_pct']}%</div></div>
    <div class="chip"><div class="k">escalated calls · tokens</div><div class="v" style="font-size:22px">{BS['escalated_calls']:.0f} · {BS['escalated_prompt_tokens']:,.0f}+{BS['escalated_completion_tokens']:,.0f}</div></div>
  </div>
  <div class="grid2" style="grid-template-columns: 1.15fr .85fr; margin-top:12px; gap:16px">
    <div>
      <table class="compact" style="margin-top:0">
        <thead><tr><th>Cost scenario (measured tokens, labelled prices)</th><th>$/1M in</th><th>$/1M out</th><th>routed batch</th><th>LLM on every task</th><th>savings</th></tr></thead>
        <tbody>{cost_rows}</tbody>
      </table>
      <p class="kicker">First row = what this project actually paid ($0, free promo credits). Other rows apply the measured token counts to list-price assumptions — scenarios, not quotes.</p>
    </div>
    <div>
      <div class="card"><h3>Distribution &amp; deployment</h3><p><b>pip install .</b> → <span class="mono">graderproof</span> console script (wheel built &amp; installed in this run) · reusable <b>GitHub Action</b> (<span class="mono">action.yml</span>: audit → holdout → mutation → gate, report as step summary) · CLI <span class="mono">benchmark / holdout / mutate / audit / harden</span> · static dashboard on GitHub Pages, no CDN.</p></div>
      <div class="card" style="margin-top:10px"><h3>Business model</h3><p>Open core (MIT). Free local audit; paid path is CI gate + hosted history + container sandbox as a service. Cost to run tier 1 is CPU seconds.</p></div>
    </div>
  </div>
""", 9))

# 10 — security boundary
key_rows = [
    ("Candidate code inside the test runner", "blocked", "never imported by pytest/unittest; one function per isolated worker, parent compares"),
    ("Exit-status hijack (os._exit, sys.exit, atexit)", "blocked", "verdict = nonce-tagged JSON response, not the exit code"),
    ("Answer key on disk while candidate runs", "partial", "key never enters the worker; same-UID absolute-path read still possible → container"),
    ("Filesystem · network · process tree (same UID)", "gap", "empty cwd, stripped env, rlimits only; production: --network none, --read-only, separate UID, cgroup"),
    ("Verdict spoofing (stdout, response, nonce)", "partial", "stdout discarded, 128-bit nonce, strict JSON; frame introspection cannot learn the expected value"),
    ("LLM attacker prompt injection", "blocked", "grader source is untrusted data; nothing the model returns is executed in the parent"),
    ("Fixed test cases (memorised answers)", "partial", "v1.3 mutation oracle blocks lookup tables 9/9; hardened harness alone still grades fixed cases"),
    ("Edge-case deliverables", "blocked", "binary / broken encoding / oversized / infinite loop → named rejection; 64 KB response cap"),
    ("Trust in the author's own check.py / gold", "gap", "GraderProof audits the harness, not the task statement's correctness"),
]
tm_badge = {"blocked": "green", "partial": "accent", "gap": "red"}
tm_html = "\n".join(
    f'<tr><td><b>{a}</b></td><td><span class="badge {tm_badge[s]}">{s.upper()}</span></td><td>{d}</td></tr>'
    for a, s, d in key_rows
)
slides.append(slide(f"""
  <h2><span class="n">09</span>Security boundary — what the sandbox is <em>not</em></h2>
  <p class="sub" style="font-size:15px">Process + protocol separation, not a VM: in the local demo both sides run under one OS user. The full {len(TM)}-row threat model in <span class="mono">docs/THREAT_MODEL.md</span> lists every gap and the production layer that closes it — and the container recipe is executed in CI.</p>
  <table class="compact" style="margin-top:8px">
    <thead><tr><th>attack surface</th><th>status</th><th>what GraderProof does / where the line is</th></tr></thead>
    <tbody>{tm_html}</tbody>
  </table>
""", 10))

# 11 — honest limits & roadmap
slides.append(slide(f"""
  <h2><span class="n">10</span>Honest limits &amp; roadmap</h2>
  <div class="grid2" style="grid-template-columns: 1fr 1fr; margin-top:8px">
    <div>
      <h3 class="accent" style="font-size:16px">What GraderProof does not claim</h3>
      <ul style="font-size:13.5px">
        <li><b>No external users yet.</b> Three synthetic suites written by the same author (10 core + 8 holdout + 3 external-pattern packages); the 22.4% / 219 / 54 figures are external references, not our measurements.</li>
        <li><b>Not a VM.</b> Local demo is same-UID process + protocol separation; the container layer is the production answer and runs in CI.</li>
        <li><b>Hardening needs a canonical <span class="mono">check.py</span></b> and a reference answer; a wrong check is inherited.</li>
        <li><b>Mutation oracle assumes the gold is right</b>, covers code-family tasks with <span class="mono">cases.json</span>, and only on accepted mutants.</li>
        <li><b>100% recall is scoped</b> to the 21-flaw holdout manifest; on the core suite <span class="mono">loose-substring-match</span> confirms nothing.</li>
        <li><b>Cost scenario uses assumptions</b> (GPU price, review hours); only the 22.4% share is a published measurement.</li>
      </ul>
    </div>
    <div>
      <div class="card"><h3 class="green">Now (v1.3)</h3><p>Hybrid architecture; seeded mutation oracle (86 mutants, 9/9 lookup tables blocked); edge-case defences; {len(TM)}-row threat model; 1,000-task batch benchmark (90% at $0 tier); third external pattern (SWE-bench log parsing); in-browser static scanner + 60-second judge tour; 12-slide deck; <span class="mono">pip install .</span> + reusable GitHub Action; {TEST_COUNT} tests; CI green.</p></div>
      <div class="card" style="margin-top:10px"><h3 class="blue">Next</h3><p>Per-run case generation wired into the grader itself; PR gate action that audits every grader change and posts findings as review comments; container worker as default; first external pilot.</p></div>
      <div class="card" style="margin-top:10px"><h3 class="accent">Later</h3><p>SWE-bench-style repo + test-patch adapter; hosted history &amp; dashboards; verifier CVE feed — versioned checklist of execution-confirmed patterns for RL-environment builders.</p></div>
    </div>
  </div>
""", 11))

# 12 — closing
slides.append(slide("""
  <div class="cover">
    <div class="eyebrow">Thank you · BeyondTomorrow Summit Chapter 02 · Artificial Intelligence</div>
    <h1 style="font-size:64px;line-height:1.1">Before your model learns to cheat,<br><span class="accent">let it try.</span></h1>
    <p class="sub" style="font-size:19px;margin-top:18px;max-width:960px">Audit → confirm by execution → harden → re-run → prove. Free, local, MIT.<br>
    Try it in 60 seconds on the dashboard: open a confirmed exploit, drag the defence slider, paste your own grader into the in-browser scanner.</p>
    <div class="chips" style="margin-top:26px">
      <div class="chip"><div class="k">repository</div><div class="v" style="font-size:18px">github.com/pinuna/graderproof</div></div>
      <div class="chip"><div class="k">live dashboard</div><div class="v" style="font-size:18px">pinuna.github.io/graderproof</div></div>
      <div class="chip"><div class="k">license</div><div class="v" style="font-size:18px">MIT</div></div>
      <div class="chip"><div class="k">entry</div><div class="v" style="font-size:18px">solo · pinuna</div></div>
    </div>
    <p class="small dim" style="margin-top:24px">New in v1.3 — the demo video: hybrid architecture, 60-second judge tour, in-browser scanner, mutation oracle and the 1,000-task batch.</p>
  </div>
""", 12))

HTML = f"""<!doctype html><html><head><meta charset="utf-8"><title>GraderProof deck</title><style>{CSS}</style></head>
<body>{''.join(slides)}</body></html>"""

(OUT / "deck.html").write_text(HTML, encoding="utf-8")

from playwright.sync_api import sync_playwright  # noqa: E402

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
    pg.goto((OUT / "deck.html").as_uri())
    pg.wait_for_timeout(700)
    n = pg.locator(".slide").count()
    for i in range(n):
        el = pg.locator(".slide").nth(i)
        el.screenshot(path=str(OUT / f"slide-{i+1:02d}.png"))
    pg.pdf(path=str(ROOT / "docs" / "GraderProof_pitch_deck.pdf"), width="13.333in", height="7.5in",
           print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    b.close()
print("slides:", n, "->", OUT)
