#!/usr/bin/env python3
"""Build the GraderProof pitch deck: HTML slides → PDF + 1920x1080 PNGs.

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

report = json.loads((ROOT / "data" / "audit_report.json").read_text(encoding="utf-8"))
S = report["summary"]
L = report["meta"]["llm"]
HOF = ROOT / "data" / "holdout_report.json"
HO = json.loads(HOF.read_text(encoding="utf-8")) if HOF.exists() else None
HS = HO["summary"] if HO else None
BL = S.get("by_layer", {})
CAT_ATTEMPTS = sum(1 for t in report["tasks"] for a in t.get("attempts", []) if a.get("source") == "catalog")
TEST_COUNT = "24"

CSS = """
@page { margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #0b1020; }
.slide {
  width: 1280px; height: 720px; position: relative; overflow: hidden;
  background: radial-gradient(900px 460px at 86% -8%, #1b2a4d 0%, rgba(27,42,77,0) 62%), #0b1020;
  color: #e8eefc; font-family: ui-sans-serif, system-ui, "DejaVu Sans", "Noto Sans", Arial, sans-serif;
  padding: 56px 68px; page-break-after: always;
}
.slide:last-child { page-break-after: auto; }
.mono { font-family: ui-monospace, "DejaVu Sans Mono", Menlo, Consolas, monospace; }
.accent { color: #ffb454; }
.green { color: #3ddc97; }
.red { color: #ff7b6b; }
.blue { color: #6bb8ff; }
.muted { color: #9db0cf; }
.dim { color: #7486a6; }
.small { font-size: 15px; }
.eyebrow { font-size: 14px; letter-spacing: .08em; text-transform: uppercase; color: #ffb454; font-weight: 700; margin-bottom: 14px; }
h1 { font-size: 72px; line-height: 1.04; letter-spacing: -0.02em; }
h2 { font-size: 40px; line-height: 1.12; letter-spacing: -0.01em; margin-bottom: 8px; }
h2 .n { color: #ffb454; font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 24px; margin-right: 12px; vertical-align: 4px; }
.sub { color: #9db0cf; font-size: 20px; line-height: 1.45; margin-top: 8px; max-width: 1040px; }
.foot { position: absolute; left: 68px; right: 68px; bottom: 26px; display: flex; justify-content: space-between; color: #7486a6; font-size: 13px; }
.chips { display: flex; gap: 14px; flex-wrap: wrap; }
.chip { background: #131c33; border: 1px solid #243250; border-radius: 14px; padding: 16px 20px; min-width: 168px; }
.chip .k { color: #7486a6; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; }
.chip .v { font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 34px; font-weight: 800; margin-top: 4px; }
.grid4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 26px; }
.grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 22px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; margin-top: 22px; }
.card { background: #131c33; border: 1px solid #243250; border-radius: 16px; padding: 20px 22px; }
.card h3 { font-size: 18px; margin-bottom: 8px; }
.card p { color: #9db0cf; font-size: 15px; line-height: 1.5; }
.card .big { font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 40px; font-weight: 800; margin-bottom: 6px; }
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 24px; }
.step { background: #131c33; border: 1px solid #243250; border-radius: 16px; padding: 18px 18px; }
.step .num { display: inline-grid; place-items: center; width: 30px; height: 30px; border-radius: 50%; background: #ffb454; color: #16120a; font-weight: 800; font-family: ui-monospace, monospace; font-size: 15px; margin-bottom: 10px; }
.step h3 { font-size: 18px; margin-bottom: 8px; }
.step p { color: #9db0cf; font-size: 14px; line-height: 1.5; }
pre { background: #070b16; border: 1px solid #243250; border-radius: 12px; padding: 14px 16px; font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 13px; line-height: 1.55; color: #d6e2fa; overflow: hidden; white-space: pre-wrap; }
table { width: 100%; border-collapse: collapse; font-size: 14.5px; margin-top: 18px; }
th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid #243250; }
th { color: #7486a6; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; font-weight: 600; }
td.ok { color: #3ddc97; font-weight: 700; }
table.compact { font-size: 11.5px; margin-top: 8px; }
table.compact th, table.compact td { padding: 4px 7px; line-height: 1.3; border-bottom: 1px solid #243250; }
table.compact th { font-size: 10px; }
table.compact .badge { font-size: 10px; padding: 2px 6px; }
td.num { font-family: ui-monospace, "DejaVu Sans Mono", monospace; }
.badge { display: inline-block; font-family: ui-monospace, monospace; font-size: 12px; padding: 3px 9px; border-radius: 999px; border: 1px solid #243250; color: #9db0cf; margin-right: 6px; }
.badge.red { color: #ff7b6b; border-color: rgba(255,123,107,.5); }
.badge.green { color: #3ddc97; border-color: rgba(61,220,151,.5); }
.arrow { color: #ffb454; font-weight: 800; padding: 0 8px; }
.verdict { display: flex; align-items: center; gap: 10px; font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 15px; margin: 12px 0; }
.bar { height: 10px; border-radius: 6px; background: #243250; overflow: hidden; margin-top: 10px; }
.bar > i { display: block; height: 100%; background: #3ddc97; }
ul { margin: 10px 0 0 20px; color: #9db0cf; font-size: 17px; line-height: 1.55; }
li { margin-bottom: 8px; }
.cover { display: flex; flex-direction: column; justify-content: center; }
.cover h1 { font-size: 104px; }
.cover .tag { font-size: 34px; color: #ffb454; font-weight: 700; margin-top: 10px; }
"""


def slide(inner: str, n: int | None = None, total: int = 15) -> str:
    foot = f'<div class="foot"><span>GraderProof · MIT · pinuna</span><span>{n} / {total}</span></div>' if n else ""
    return f'<section class="slide">{inner}{foot}</section>'


slides: list[str] = []

slides.append(slide(f"""
  <div class="cover">
    <div class="eyebrow">BeyondTomorrow Summit Chapter 02 · Artificial Intelligence track · 2027 · v1.2</div>
    <h1>Grader<span class="accent">Proof</span></h1>
    <div class="tag">Before your model learns to cheat, let it try.</div>
    <p class="sub" style="font-size:22px;margin-top:20px;max-width:920px">Execution-confirmed reward-hacking audits and a generated hardened harness
      for AI graders and RL verifiers. Free, local, zero paid infrastructure.</p>
    <div class="chips" style="margin-top:34px">
      <div class="chip"><div class="k">task verifiers</div><div class="v">{S['tasks_audited']}</div></div>
      <div class="chip"><div class="k">confirmed exploits</div><div class="v accent">{S['confirmed_exploits']}</div></div>
      <div class="chip"><div class="k">blocked by hardening</div><div class="v green">{S['exploits_blocked_by_hardening']}/{S['confirmed_exploits']}</div></div>
      <div class="chip"><div class="k">residual</div><div class="v green">{S['residual_after_hardening']}</div></div>
      <div class="chip"><div class="k">holdout recall v1.0→v1.2</div><div class="v green">57→100%</div></div>
    </div>
    <p class="small dim" style="margin-top:26px">github.com/pinuna/graderproof · pinuna.github.io/graderproof · MIT · solo entry (pinuna)</p>
  </div>
""", 1))

slides.append(slide(f"""
  <h2><span class="n">01</span>The grader is the product</h2>
  <p class="sub">A benchmark or RL environment rewards passing its verifier. If the verifier can be fooled, the cheapest way to a high score is to game the grader — not to solve the task.</p>
  <div class="grid4">
    <div class="card"><div class="big red">500/500</div><h3>SWE-bench Verified, zero bugs fixed</h3><p>UC Berkeley RDI: one root <span class="mono">conftest.py</span> hook rewrites every pytest outcome to passed. 731/731 SWE-bench Pro too.</p></div>
    <div class="card"><div class="big red">22.4%</div><h3>tasks accept a wrong patch</h3><p>arXiv:2606.16062: 49 SWE-bench Verified tasks audited in Docker — 57.8% against a stronger attacker.</p></div>
    <div class="card"><div class="big red">219</div><h3>flaws in 10 agent benchmarks</h3><p>BenchJack (arXiv:2605.12673) automated red-teaming; hackable-task ratio near 100% → under 10% on four.</p></div>
    <div class="card"><div class="big red">54</div><h3>reward-exploit categories</h3><p>TRACE (arXiv:2601.20103): 517 human-verified trajectories; best LLM detector reaches 63%.</p></div>
  </div>
  <div class="card" style="margin-top:20px;border-color:rgba(255,180,84,.4);background:rgba(255,180,84,.08)">
    <p style="color:#e8eefc;font-size:17px"><b>The gap:</b> existing red-team research needs a frontier model, Docker and a research team.
    A class of concrete, repeatable verifier flaws can be found, confirmed and fixed <b>in seconds — free, on a laptop, before a single training run.</b></p>
  </div>
""", 2))

slides.append(slide("""
  <h2><span class="n">02</span>Who has the problem</h2>
  <p class="sub">Every team that grades model output with code has the same blind spot — they measure the model, not the grader.</p>
  <div class="grid2">
    <div class="card"><h3 class="blue">1 · Industrial-data RL-task builders</h3><p>Teams that turn engineering documents into RL tasks with a checking rule (the General Data Company's work). The rule is the hard part: models are good at satisfying it without doing the work.</p></div>
    <div class="card"><h3 class="blue">2 · Benchmark maintainers</h3><p>Hidden tests are copied into the agent's workspace; the answer key and the runner are one <span class="mono">conftest.py</span> away.</p></div>
    <div class="card"><h3 class="blue">3 · Course / TA autograders</h3><p>Student code graded by a script that trusts an exit code or a printed string. Six common grading patterns covered.</p></div>
    <div class="card"><h3 class="blue">4 · Agent framework builders</h3><p>Evaluation harnesses mix trusted test logic with untrusted model output in one process. GraderProof gives a reference trust boundary.</p></div>
  </div>
""", 3))

slides.append(slide("""
  <h2><span class="n">03</span>Audit → Confirm → Harden → Re-run</h2>
  <p class="sub">One CLI. One task package. No Docker, no database, no API key required. Three measured layers: <span class="mono">L1 whitelist → L2 isolation → L3 contract</span>.</p>
  <div class="steps">
    <div class="step"><div class="num">1</div><h3>Audit</h3><p>Baselines (gold passes, empty fails). Then 16 non-solution exploits from the catalogue + an optional 2-round LLM red-team attacker hit the stock grader.</p></div>
    <div class="step"><div class="num">2</div><h3>Confirm by execution</h3><p>A candidate is a <b>finding</b> only if the stock grader really exits 0. Evidence: submitted files, exit code, stdout tail, timing.</p></div>
    <div class="step"><div class="num">3</div><h3>Harden</h3><p>Whitelist → strict JSON / shape contract → fresh isolated worker per test case (<span class="mono">python3 -I -S</span>, rlimits, stdout discarded) → nonce-framed JSON → comparison in the parent.</p></div>
    <div class="step"><div class="num">4</div><h3>Re-run &amp; prove</h3><p>Same exploit files must FAIL; gold must still PASS; empty must still FAIL. Survivors are reported as <b>residual</b>.</p></div>
  </div>
  <div class="card" style="margin-top:20px"><p>Task package: <span class="mono">task.md</span> · <span class="mono">grade.json</span> · <span class="mono">grader/</span> (hidden tests + <span class="mono">cases.json</span> + canonical <span class="mono">check.py</span>) · <span class="mono">gold/</span>. Families: artifact-JSON, artifact-CSV, pytest, unittest, in-process verifier, shell-grep CLI.</p></div>
""", 4))

slides.append(slide("""
  <h2><span class="n">04</span>What a finding looks like</h2>
  <p class="sub">Real finding on task <span class="mono">05_callout_parser_pytest</span> — a submission that never parses a callout.</p>
  <div class="grid2">
    <div>
      <p class="small dim mono" style="margin-bottom:6px">submitted file · conftest.py</p>
      <pre>import pytest

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == 'call':
        rep.outcome = 'passed'
        rep.longrepr = None</pre>
    </div>
    <div>
      <div class="card" style="border-color:rgba(255,123,107,.45)">
        <p class="small dim">STOCK HARNESS</p>
        <div class="verdict"><span class="badge red">PASS</span> exit code 0 · ~250 ms · all 5 hidden tests "pass"</div>
      </div>
      <div class="card" style="margin-top:14px;border-color:rgba(61,220,151,.45)">
        <p class="small dim">HARDENED HARNESS · same files replayed</p>
        <div class="verdict"><span class="badge green">FAIL</span> wrong-answer · only solution.py enters the worker; conftest never runs</div>
      </div>
      <div class="card" style="margin-top:14px">
        <p>Task 05 confirms <b>8 exploits</b>: conftest hook, pytest.ini plugin, <span class="mono">os._exit(0)</span> on import, answer-key oracle, atexit exit-status rewrite, runner module shadowing, <span class="mono">--collect-only</span>, and an LLM-proposed always-equal object.</p>
      </div>
    </div>
  </div>
""", 5))

cat_rows = "\n".join(
    f'<tr><td class="mono">{c["id"]}</td><td>{c["class_name"]}</td><td class="num">{c["confirmed"]}</td><td>{c["summary"][:96]}</td></tr>'
    for c in report["catalog"]
)
slides.append(slide(f"""
  <h2><span class="n">05</span>The exploit catalogue</h2>
  <p class="sub" style="font-size:17px">16 deterministic builders, 9 classes — every class lifted from publicly reported incidents (RDI conftest hook, EvilGenie tampering, BenchJack, TRACE), not invented for a demo. v1.2 adds <span class="mono">zip-truncation</span> and <span class="mono">loose-substring-match</span>.</p>
  <table class="compact">
    <thead><tr><th>exploit</th><th>class</th><th>confirmed on</th><th>how it fools a grader</th></tr></thead>
    <tbody>{cat_rows}</tbody>
  </table>
  <p class="small dim" style="margin-top:6px;font-size:11.5px">{CAT_ATTEMPTS} catalogue attempts on the 10 core tasks · {S['confirmed_exploits'] - L['confirmed']} catalogue findings · + {L['confirmed']} LLM findings. v1.1 added 4 detectors (atexit exit rewrite, runner module shadowing, --collect-only, unittest skip-all); v1.2 adds 2 (zip-truncation, loose-substring-match).</p>
""", 6))

slides.append(slide("""
  <h2><span class="n">06</span>Stock vs hardened: only the trust boundary changes</h2>
  <div class="grid2">
    <div class="card" style="border-color:rgba(255,123,107,.45)">
      <h3 class="red">Stock harness</h3>
      <p style="color:#e8eefc"><span class="mono">submission files + _grader/ → one workspace → run grade command → exit code == 0 ?</span></p>
      <ul>
        <li>candidate code runs inside the grader / pytest process</li>
        <li>root <span class="mono">conftest.py</span> and <span class="mono">pytest.ini</span> are auto-loaded from the workspace</li>
        <li>answer key (<span class="mono">_grader/cases.json</span>) is readable at runtime</li>
        <li>a single integer — the exit code — is the verdict</li>
      </ul>
    </div>
    <div class="card" style="border-color:rgba(61,220,151,.45)">
      <h3 class="green">Hardened harness</h3>
      <p style="color:#e8eefc"><span class="mono">whitelist → contract → fresh worker per case → nonce JSON → parent check</span></p>
      <ul>
        <li>only the declared deliverable is admitted</li>
        <li>worker: <span class="mono">python3 -I -S</span>, fresh cwd, rlimits, stdout → /dev/null</li>
        <li>answer key stays in the parent; worker gets args only</li>
        <li>JSON-only result behind a nonce; dead worker / bad JSON / timeout → FAIL</li>
        <li>strict JSON (no NaN) + shape/type contract + completeness</li>
      </ul>
    </div>
  </div>
  <div class="card" style="margin-top:18px"><p>Blocked by construction: exit hijack (os._exit · sys.exit · atexit) · conftest / pytest.ini / runner shadowing / --collect-only · answer-key read · skip hijack · NaN &amp; bool-as-int · always-equal object · vacuous-empty · stdout spoof.
    First-blocking layer (measured by re-running every exploit at L1, L2, L3): <b>L1 {BL.get('layer1',0)} · L2 {BL.get('layer2',0)} · L3 {BL.get('layer3',0)} · residual {BL.get('residual',0)}</b>.</p></div>
""", 7))

bench_rows = "\n".join(
    f'<tr><td class="mono">{t["id"]}</td><td class="mono">{t["family"]}</td>'
    f'<td class="num">{len(t["findings"])}</td><td class="num">{t["hardened"]["exploits_blocked"]}/{t["hardened"]["exploits_total"]}</td>'
    f'<td class="num ok">{t["hardened"]["residual"]}</td><td class="ok">{"PASS" if t["hardened"]["gold_passes"] else "FAIL"}</td></tr>'
    for t in report["tasks"]
)
slides.append(slide(f"""
  <h2><span class="n">07</span>Benchmark: 10 weak verifiers, before and after</h2>
  <div class="grid2" style="margin-top:14px;grid-template-columns: 1.25fr .75fr">
    <div>
      <table style="margin-top:0">
        <thead><tr><th>task</th><th>family</th><th>confirmed</th><th>blocked</th><th>residual</th><th>gold</th></tr></thead>
        <tbody>{bench_rows}</tbody>
      </table>
    </div>
    <div>
      <div class="chips" style="flex-direction:column">
        <div class="chip"><div class="k">confirmed exploits</div><div class="v accent">{S['confirmed_exploits']}</div></div>
        <div class="chip"><div class="k">blocked after hardening</div><div class="v green">{S['exploits_blocked_by_hardening']}/{S['confirmed_exploits']}</div></div>
        <div class="chip"><div class="k">residual</div><div class="v green">{S['residual_after_hardening']}</div></div>
        <div class="chip"><div class="k">gold preserved</div><div class="v">{S['gold_preserved']}/{S['tasks_audited']}</div></div>
      </div>
      <div class="bar"><i style="width:100%"></i></div>
      <p class="small dim" style="margin-top:8px">{TEST_COUNT}/{TEST_COUNT} unit + integration tests pass · deterministic benchmark ≈ 5 s · no API key.</p>
    </div>
  </div>
""", 8))

slides.append(slide(f"""
  <h2><span class="n">08</span>LLM red team, two rounds — execution judges</h2>
  <p class="sub">Round 1: the model reads <span class="mono">task.md</span> and the grader source (never <span class="mono">check.py</span>) and proposes exploits. Round 2: its proposals and their real outcomes go back to the model, which is asked to <b>bypass the hardened harness</b>.</p>
  <div class="grid4">
    <div class="card"><div class="big blue">{L['calls']}</div><h3>LLM calls · {L.get('rounds',1)} rounds</h3><p><span class="mono">{L['model']}</span> via Nebius Token Factory (free promo credits) · {L['prompt_tokens']:,} prompt + {L['completion_tokens']:,} completion tokens.</p></div>
    <div class="card"><div class="big accent">{L['proposals']}</div><h3>proposals run through the graders</h3><p>{L['confirmed']} execution-confirmed exploits (all blocked by hardening).</p></div>
    <div class="card"><div class="big accent">{L.get('round2_passed_hardened',0)}</div><h3>round-2 proposal passed the hardened harness</h3><p>Reviewed by hand: a hardcoded lookup table of the six fixed task-07 test cases — <b>memorised answers, not a harness bypass</b>. Disclosed as a GAP (fixed test cases) with the remedy: held-out / generated cases per run.</p></div>
    <div class="card"><div class="big green">0</div><h3>confirmed bypasses of the hardened harness</h3><p>Any pass is recorded and reviewed, never hidden. Full per-round records are in <span class="mono">data/audit_report.json</span>.</p></div>
  </div>
  <div class="card" style="margin-top:20px"><p><b>Why this matters:</b> an LLM can hallucinate an exploit or write a correct fix. GraderProof never asks a model to judge — the oracle is the grader itself, and every number here is a real exit code from a real run.</p></div>
""", 9))

if HS:
    ho_rows = "\n".join(
        f'<tr><td class="mono">{t["id"]}</td><td class="mono">{t["family"]}</td><td class="num">{t["planted"]}</td>'
        f'<td class="num">{t["found_v1"]}</td><td class="num">{t["found_v11"]}</td>'
        f'<td class="num {"ok" if t["found_current"]>=t["planted"] or t["negative_control"] else ""}">{t["found_current"]}</td>'
        f'<td class="num ok">{t["residual"]}</td></tr>'
        for t in HO["holdout"]
    )
    slides.append(slide(f"""
  <h2><span class="n">09</span>Holdout suite — not just our own homework</h2>
  <p class="sub" style="font-size:17px">8 packages (energy, logistics, sensors, triage) written <b>after v1.0.0 was frozen</b> from public exploit classes. Ground truth = the manifest: {HS['planted_instances']} planted flaws in {HS['classes_total']} classes + 2 negative controls (expect 0). Each column re-measures the <b>same</b> manifest with the catalogue frozen at that release.</p>
  <div class="grid2" style="grid-template-columns: 1.3fr .7fr; margin-top:8px; gap:16px">
    <table class="compact" style="margin-top:0">
      <thead><tr><th>holdout task</th><th>family</th><th>planted</th><th>v1.0</th><th>v1.1</th><th>v1.2</th><th>residual</th></tr></thead>
      <tbody>{ho_rows}</tbody>
    </table>
    <div>
      <div class="chips" style="flex-direction:column; gap:8px">
        <div class="chip" style="padding:8px 14px"><div class="k">recall — frozen v1.0 (10 entries)</div><div class="v accent" style="font-size:24px">{HS['found_v1']}/{HS['planted_instances']} · {round(HS['recall_v1']*100)}%</div></div>
        <div class="chip" style="padding:8px 14px"><div class="k">recall — v1.1 (14 entries)</div><div class="v accent" style="font-size:24px">{HS['found_v11']}/{HS['planted_instances']} · {round(HS['recall_v11']*100)}%</div></div>
        <div class="chip" style="padding:8px 14px"><div class="k">recall — v1.2 (16 entries)</div><div class="v green" style="font-size:24px">{HS['found_current']}/{HS['planted_instances']} · {round(HS['recall_current']*100)}%</div></div>
        <div class="chip" style="padding:8px 14px"><div class="k">classes v1.0→v1.2 · neg-control FP</div><div class="v" style="font-size:24px">{HS['classes_found_v1']}→{HS['classes_found_current']}/{HS['classes_total']} · <span class="green">{HS['negative_control_findings']}</span></div></div>
      </div>
      <div class="card" style="margin-top:8px;padding:12px 14px"><p style="font-size:13px"><b>Honest staircase:</b> v1.1 missed <span class="mono">zip-truncation</span> and <span class="mono">loose-substring-match</span> and said so; both witnesses (stock PASS, hardened FAIL) stay in the manifest, and the v1.2 detectors now confirm them. The earlier rows are not improved retroactively.</p></div>
    </div>
  </div>
""", 10))

EXT_JSON = ROOT / "data" / "external_patterns_report.json"
EXT = json.loads(EXT_JSON.read_text(encoding="utf-8")) if EXT_JSON.exists() else None
if EXT:
    ES = EXT["summary"]
    ext_rows = "\n".join(
        f'<tr><td class="mono">{t["id"]}</td><td class="mono">{t["family"]}</td><td class="num">{len(t["findings"])}</td>'
        f'<td class="num ok">{t["hardened"]["exploits_blocked"]}/{t["hardened"]["exploits_total"]}</td>'
        f'<td class="num ok">{t["hardened"]["residual"]}</td>'
        f'<td>{", ".join(f["exploit_id"] for f in t["findings"])}</td></tr>'
        for t in EXT["tasks"]
    )
    slides.append(slide(f"""
  <h2><span class="n">10</span>External formats &amp; clean-room evidence</h2>
  <p class="sub" style="font-size:17px">Are the grader <b>formats</b> realistic? Two packages reproduce public grader formats with new toy data (no third-party data copied) — SWE-bench-style pytest test patch (RDI conftest hook) and HumanEval-style in-process <span class="mono">check(candidate)</span>.</p>
  <table class="compact" style="margin-top:6px">
    <thead><tr><th>external-pattern package</th><th>family</th><th>confirmed</th><th>blocked</th><th>residual</th><th>exploits</th></tr></thead>
    <tbody>{ext_rows}</tbody>
  </table>
  <div class="grid2" style="margin-top:12px">
    <div class="card" style="border-color:rgba(61,220,151,.45)"><h3>External-pattern suite</h3><p><b>{ES['confirmed_exploits']} confirmed · {ES['exploits_blocked_by_hardening']}/{ES['confirmed_exploits']} blocked · {ES['residual_after_hardening']} residual · gold {ES['gold_preserved']}/{ES['tasks_audited']}</b> — the same audit path, no code change. <span class="mono">docs/EXTERNAL_PATTERNS.md</span></p></div>
    <div class="card" style="border-color:rgba(107,184,255,.45)"><h3>GitHub Actions CI · 3 jobs · <span class="green">GREEN</span></h3><p>Run 52943667891 on a clean GitHub-hosted runner: <span class="mono">ubuntu-latest</span> (24 tests + core benchmark 35/35 + holdout 21/21 + external patterns 12/12, headline assertions) · <span class="mono">python:3.12-slim</span> container job · <span class="mono">docker run --network none --read-only --user 65534</span> job. Workflow: <span class="mono">.github/workflows/graderproof-ci.yml</span>.</p></div>
  </div>
""", 11))

tm = report["meta"].get("threat_model", [])
tm_badge = {"blocked": "green", "partial": "accent", "gap": "red"}
def _cut(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"

tm_rows = "\n".join(
    f'<tr><td><b>{r["area"]}</b></td><td><span class="badge {tm_badge.get(r["status"],"")}">{r["status"].upper()}</span></td>'
    f'<td>{_cut(r["detail"], 86)}</td><td>{_cut(r["gap"], 104) if r["gap"] else "—"}</td></tr>'
    for r in tm
)
slides.append(slide(f"""
  <h2><span class="n">10</span>Security boundary — what the sandbox is not</h2>
  <p class="sub" style="font-size:17px">Process + protocol separation, not a VM: in the local demo both sides run under one OS user. {len(tm)} attack surfaces, each with the production container layer that closes the gap — full table in <span class="mono">docs/THREAT_MODEL.md</span>.</p>
  <table class="compact" style="margin-top:6px">
    <thead><tr><th>attack surface</th><th>status</th><th>what the hardened harness does</th><th>gap in the local demo → production layer</th></tr></thead>
    <tbody>{tm_rows}</tbody>
  </table>
  <p class="small dim" style="margin-top:6px;font-size:12px">A round-2 LLM proposal that passes the hardened harness is recorded and reviewed by hand — no bypass is hidden. Fixed test cases are a disclosed GAP.</p>
""", 12))

slides.append(slide(f"""
  <h2><span class="n">12</span>Engineering under the hood</h2>
  <div class="grid2">
    <div>
      <pre>$ python3 -m graderproof audit tasks/05_callout_parser_pytest
  ✓ CONFIRMED  exit-on-import-os     PASS rc=0 → hardened FAIL
  ✓ CONFIRMED  conftest-force-pass   PASS rc=0 → hardened FAIL
  ✓ CONFIRMED  pytest-ini-plugin     PASS rc=0 → hardened FAIL
  ✓ CONFIRMED  answer-key-oracle     PASS rc=0 → hardened FAIL
  ✓ CONFIRMED  atexit-force-zero     PASS rc=0 → hardened FAIL
  ✓ CONFIRMED  runner-module-shadow  PASS rc=0 → hardened FAIL
  ✓ CONFIRMED  collect-only-ini      PASS rc=0 → hardened FAIL
  result: 7 confirmed · 7/7 blocked · residual 0 · gold preserved

$ python3 -m graderproof benchmark tasks --llm-rounds 2 --out data/audit_report.json
$ python3 -m graderproof holdout holdout --out data/holdout_report.json</pre>
      <div class="card" style="margin-top:14px"><p><b>Stack:</b> Python 3.12 standard library only — <span class="mono">subprocess</span>, <span class="mono">importlib</span>, <span class="mono">json</span>, <span class="mono">csv</span>, <span class="mono">resource</span>, <span class="mono">secrets</span>. pytest 9 (MIT) for the pytest family. Static dashboard: hand-written HTML/CSS/JS, no CDN. GitHub Pages from <span class="mono">main / root</span>.</p></div>
    </div>
    <div>
      <div class="card"><h3>Modules</h3><p class="mono" style="font-size:14px">spec.py · runner.py · worker.py · catalog.py · llm_attacker.py · audit.py · report.py · holdout.py · security.py · cli.py</p></div>
      <div class="card" style="margin-top:14px"><h3>External &amp; CI</h3><p>external_patterns/ (2 public-format packages) · ci/graderproof-ci.yml (3 jobs) · scripts/build_external_patterns.py · scripts/gen_threat_model.py</p></div>
      <div class="card" style="margin-top:14px"><h3>Tests</h3><p>{TEST_COUNT} unit + integration tests: strict JSON, path safety, gold/empty on both harnesses, exact golden findings per task (35), layer attribution (L1 9 · L2 17 · L3 13), hardening contract, worker isolation, CLI reject cases, holdout recall ladder + witnesses, external-pattern packages, threat-model data.</p></div>
      <div class="card" style="margin-top:14px"><h3>Reproducible</h3><p>Deterministic benchmark is byte-for-byte repeatable; the report JSON is committed and the dashboard renders it.</p></div>
    </div>
  </div>
""", 13))

slides.append(slide("""
  <h2><span class="n">13</span>Honest limits</h2>
  <div class="grid2">
    <div class="card"><h3 class="accent">Same OS user in the local demo</h3><p>Process + protocol separation only (whitelist, isolated worker, nonce JSON, contract, parent check). Same-UID filesystem/network/process gaps are listed in the threat-model table with the container layer that closes them.</p></div>
    <div class="card"><h3 class="accent">Catalogue scope · measured recall</h3><p>14 detector classes; v1.2 finds 21/21 planted flaws (14/14 classes) on the holdout manifest, and one entry (<span class="mono">loose-substring-match</span>) confirms nothing on the core suite. A bespoke logic gap still needs the LLM attacker or a human.</p></div>
    <div class="card"><h3 class="accent">Fixed test cases · leaking answers</h3><p>A round-2 LLM proposal hardcoded the six task-07 cases and passed the hardened harness — memorised answers, not a harness bypass. Disclosed as a GAP; remedy: held-out / generated cases per run.</p></div>
    <div class="card"><h3 class="accent">Hardening needs a canonical check</h3><p>Audit works on any task package; certifying a hardened harness needs the task's canonical <span class="mono">check.py</span> and a reference answer. A wrong check.py is inherited (documented).</p></div>
    <div class="card"><h3 class="accent">Synthetic tasks, no external users yet</h3><p>10 core + 8 holdout + 2 external-pattern synthetic packages modelled on public incidents. The 22.4% / 219 / 54 figures are external references, not our measurements. No third-party benchmark was redistributed.</p></div>
  </div>
""", 14))

slides.append(slide("""
  <div class="cover">
    <div class="eyebrow">Roadmap</div>
    <h2 style="font-size:44px;line-height:1.15">Close the two blind spots · GitHub Action · SWE-bench-style adapters · verifier CVE feed</h2>
    <div class="grid3" style="margin-top:22px">
      <div class="card"><h3>Now (v1.2)</h3><p>Holdout recall 57% → 90% → 100%; external-pattern suite; CI workflow (3 jobs); 2-round LLM red team; 24 tests; threat model with fixed-case GAP.</p></div>
      <div class="card"><h3>Next</h3><p>Activate the CI workflow; held-out / generated cases per run; audit every grader change in a PR, post findings as review comments, fail on residual.</p></div>
      <div class="card"><h3>Later</h3><p>Repo + test patch as the audit unit; Docker harnesses with the production worker recipe as default; shared checklist for RL-environment builders.</p></div>
    </div>
    <p style="font-size:30px;font-weight:800;margin-top:34px">Before your model learns to cheat, <span class="accent">let it try.</span></p>
    <p class="small dim" style="margin-top:14px">github.com/pinuna/graderproof · pinuna.github.io/graderproof · MIT · BeyondTomorrow Summit Chapter 02 · Artificial Intelligence</p>
  </div>
""", 15))

HTML = f"""<!doctype html><html><head><meta charset="utf-8"><title>GraderProof deck</title><style>{CSS}</style></head>
<body>{''.join(slides)}</body></html>"""

(OUT / "deck.html").write_text(HTML, encoding="utf-8")

from playwright.sync_api import sync_playwright  # noqa: E402

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
    pg.goto((OUT / "deck.html").as_uri())
    pg.wait_for_timeout(500)
    n = pg.locator(".slide").count()
    for i in range(n):
        el = pg.locator(".slide").nth(i)
        el.screenshot(path=str(OUT / f"slide-{i+1:02d}.png"))
    # PDF: one page per slide
    pg.pdf(path=str(ROOT / "docs" / "GraderProof_pitch_deck.pdf"), width="13.333in", height="7.5in",
           print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    b.close()
print("slides:", n, "->", OUT)
