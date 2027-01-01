#!/usr/bin/env python3
"""Render docs/THREAT_MODEL.md from graderproof.security + the committed audit report numbers."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graderproof.security import DEFENSE_LAYERS, PRODUCTION_RECIPE, THREAT_MODEL  # noqa: E402


def main() -> int:
    report = json.loads((ROOT / "data" / "audit_report.json").read_text(encoding="utf-8"))
    s = report["summary"]
    llm = report["meta"].get("llm") or {}
    label = {"blocked": "BLOCKED", "partial": "PARTIAL", "gap": "GAP"}
    L: list[str] = []
    L.append("# GraderProof — Security Boundary & Threat Model")
    L.append("")
    L.append("What the hardened harness guarantees, what it only partially covers, and what it does **not**")
    L.append("cover in the local demo. Every row has a matching experiment or a matching code path; the same")
    L.append("table is rendered on the dashboard (section *Boundary*) from `data/audit_report.json`.")
    L.append("")
    L.append("> **One sentence:** GraderProof separates candidate code from the grader *by process and")
    L.append("> protocol* — it is **not a VM/container sandbox**. The local demo runs both sides under one OS")
    L.append("> user; production adds a container (or a separate UID) as the outer layer.")
    L.append("")
    L.append("## 1. Defence layers (each one is measured, not claimed)")
    L.append("")
    L.append("`hardened_grade(spec, files, layer=1|2|3)` is a real execution mode. Every confirmed exploit")
    L.append("is re-run at L1 and L2 and assigned the **first layer that blocks it** (`blocked_at_layer`).")
    L.append("")
    L.append("| Layer | Name | What it does | Blocks |")
    L.append("|---|---|---|---|")
    for d in DEFENSE_LAYERS:
        L.append(f"| L{d['id']} | {d['name']} | {d['summary']} | {d['blocks']} |")
    L.append("")
    L.append(f"Measured on the committed run ({s['tasks_audited']} core task packages, "
             f"{s['confirmed_exploits']} confirmed exploits"
             + (f" incl. {llm.get('confirmed', 0)} LLM findings" if llm.get("used") else "")
             + "):")
    L.append("")
    bl = s.get("by_layer", {})
    L.append("| First blocking layer | Confirmed exploits blocked |")
    L.append("|---|---:|")
    L.append(f"| L1 · whitelist | {bl.get('layer1', 0)} |")
    L.append(f"| L2 · isolation | {bl.get('layer2', 0)} |")
    L.append(f"| L3 · contract + completeness | {bl.get('layer3', 0)} |")
    L.append(f"| residual | {bl.get('residual', 0)} |")
    L.append("")
    L.append("## 2. Threat model — attack surface by attack surface")
    L.append("")
    L.append("| Attack surface | Status | What the hardened harness does | Gap in the local demo | Production layer |")
    L.append("|---|---|---|---|---|")
    for r in THREAT_MODEL:
        gap = r.get("gap") or "—"
        L.append(f"| {r['area']} | **{label[r['status']]}** | {r['detail']} | {gap} | {r['production']} |")
    L.append("")
    L.append("Status legend: **BLOCKED** = the protocol closes it; **PARTIAL** = closed for the exploit")
    L.append("classes we test, with a named caveat; **GAP** = deliberately not covered by the local demo")
    L.append("(same OS user), closed by the production layer.")
    L.append("")
    L.append("## 3. Production worker recipe")
    L.append("")
    L.append("```bash")
    L.append(PRODUCTION_RECIPE)
    L.append("```")
    L.append("")
    L.append("The protocol does not change in production: the parent still owns the answer key and `check.py`,")
    L.append("the worker still receives only the test input and returns one nonce-tagged JSON value, and a dead")
    L.append("worker or bad JSON still fails. The container only closes the *same-UID* gaps above")
    L.append("(filesystem, network, process tree, cgroups).")
    L.append("")
    L.append("## 4. Toward formal isolation (roadmap)")
    L.append("")
    L.append("- **gVisor / Firecracker microVM per case** — syscall filtering stronger than seccomp, no shared kernel objects.")
    L.append("- **Nonce injection after the candidate returns** — the parent writes the nonce through a pipe the candidate never reads, so in-process stack introspection cannot forge a response.")
    L.append("- **Cgroup v2 limits** — `pids.max`, `memory.max`, `cpu.max` plus a wall-clock timeout that kills the process group.")
    L.append("- **Network namespace (`--network none`)** — no sockets from candidate code.")
    L.append("- **Separate UID per worker** with the task directory mode `0700` owned by the parent user.")
    L.append("- **Held-out / generated cases per run** — the v1.3 `graderproof mutate` prototype generates seeded fresh cases and uses the gold as oracle (86 mutants, 9/9 lookup tables blocked); production should generate the cases the grader itself uses.")
    L.append("")
    L.append("## 5. What GraderProof does *not* claim")
    L.append("")
    L.append("- It does not prove the task statement is right, only that the harness around the task's")
    L.append("  canonical `check.py` cannot be fooled by the tested exploit classes.")
    L.append("- It does not audit arbitrary Docker/VM harnesses today (only the six task families it knows).")
    L.append("- The LLM attacker is a generator of candidates, not a detector: a proposal is never trusted.")
    L.append("- The local demo does not sandbox the OS user — see §2 and the container recipe in §3.")
    L.append("- The hardened harness alone grades fixed test cases; a memorised answer table passes it.")
    L.append("  The separate seeded mutation check (`graderproof mutate`, v1.3) catches it on code tasks")
    L.append("  (see the *Fixed test cases* row in §2), assuming the gold solution is correct.")
    L.append("")
    out = ROOT / "docs" / "THREAT_MODEL.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", out, f"({len(THREAT_MODEL)} threat rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
