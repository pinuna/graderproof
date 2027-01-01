#!/usr/bin/env python3
"""Attach the v1.3 additions to the committed audit report and regenerate derived docs.

  * meta.version -> 1.3.0, meta.threat_model / meta.layers from graderproof.security (v1.3 rows)
  * meta.mutation, meta.benchmark_1000, meta.edge_cases summaries from the v1.3 reports
  * docs/AUDIT_REPORT.md re-rendered from the patched report; docs/THREAT_MODEL.md regenerated
Run:  python3 scripts/sync_v13_report.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graderproof.security import DEFENSE_LAYERS, THREAT_MODEL  # noqa: E402
from graderproof.report import render_markdown  # noqa: E402

p = ROOT / "data" / "audit_report.json"
report = json.loads(p.read_text(encoding="utf-8"))
mut = json.loads((ROOT / "data" / "mutation_report.json").read_text(encoding="utf-8"))
b1k = json.loads((ROOT / "data" / "benchmark_1000.json").read_text(encoding="utf-8"))
ext13 = json.loads((ROOT / "data" / "external_patterns_v13_report.json").read_text(encoding="utf-8"))

report["meta"]["version"] = "1.3.0"
report["meta"]["patched_at"] = time.strftime("%Y-%m-%d %H:%M:%S KST", time.localtime())
report["meta"]["layers"] = DEFENSE_LAYERS
report["meta"]["threat_model"] = THREAT_MODEL
report["meta"]["mutation"] = mut["summary"]
report["meta"]["benchmark_1000"] = b1k["summary"]
report["meta"]["external_patterns_v13"] = ext13["summary"]
report["meta"]["edge_cases"] = {
    "deliverable-encoding": "binary / NUL / control characters / unpaired surrogates rejected before the family harness",
    "deliverable-too-large": "> 64 KB deliverable rejected",
    "response-too-large": "> 64 KB worker JSON response rejected",
    "output-too-large": "> 64 KB CLI stdout rejected",
    "worker-timeout": "RLIMIT_CPU 5 s + per-case timeout -> FAIL (infinite loop)",
    "empty": "empty deliverable rejected by the family contract (strict JSON / CSV / no structured result)",
}
p.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT / "docs" / "AUDIT_REPORT.md").write_text(render_markdown(report), encoding="utf-8")
subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_threat_model.py")], check=True)
print("synced audit_report.json -> v1.3.0, threat rows:", len(THREAT_MODEL))
