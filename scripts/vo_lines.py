#!/usr/bin/env python3
"""Generate the English voice-over cues for the GraderProof v1.2 demo video."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

VIDEO = Path(__file__).resolve().parents[1] / "video"
AUDIO = VIDEO / "audio"
AUDIO.mkdir(parents=True, exist_ok=True)
VOICE = "Charon"

CUES = {
    "s01": "Every automated grader makes a promise: pass this, and you solved the task. GraderProof asks a simpler question first. Can the grader be tricked?",
    "s02": "In twenty twenty-six, the answer was often yes. One conftest hook resolved all five hundred SWE-bench Verified instances with zero fixes. BenchJack found two hundred nineteen flaws across ten benchmarks.",
    "s03": "Point GraderProof at a task package. It runs baselines, fires sixteen exploits, and optionally an LLM red-team attacker. A candidate is a finding only if the stock grader really exits zero. Then it derives a hardened harness and replays the same exploits to prove they fail.",
    "s04": "Here is a real finding. On a pytest task, a conftest hook forces every test to pass, and the stock grader exits zero. Replayed against the hardened harness, the same files fail: only solution dot py enters an isolated worker, so the hook never runs.",
    "s06": "The live dashboard tells the whole story. In the playground, drag the defence-layer slider from zero to three: the residual count is recomputed from recorded runs, thirty-nine at the stock harness, zero at layer three. The holdout section shows the recall staircase: fifty-seven percent, ninety percent, one hundred.",
    "s07": "Run it yourself in one command. The audit confirms eight exploits on this pytest task. The holdout validation confirms twenty-one of twenty-one planted flaws, and twenty-four tests pass. The deterministic benchmark takes about five seconds and needs no API key.",
    "s08": "Across ten weak verifiers: thirty-nine confirmed exploits, thirty-nine blocked after hardening, zero residual, and every gold solution still passes.",
    "s09": "The LLM proposes, execution decides. Two rounds, seven proposals, four confirmed and blocked. One round-two proposal passed the hardened harness: a hardcoded lookup table of the fixed test cases, memorised answers, not a bypass. We disclose it as a gap.",
    "s10": "The holdout suite was written after version one was frozen, with ground truth in a manifest. The frozen catalogue found twelve of twenty-one; version one point one found nineteen; version one point two closes the last two blind spots: twenty-one of twenty-one, every class, zero false positives.",
    "s11": "Two external packages reproduce public grader formats: a SWE-bench style pytest patch and a HumanEval style in-process check. Twelve exploits confirmed, twelve blocked. The whole suite is packaged as a GitHub Actions workflow with clean-runner, container, and read-only Docker jobs.",
    "s12": "We are honest about the limits. The local demo runs both processes under one OS user, and production adds a container as the outer layer. Twelve attack surfaces are listed with what closes each gap, and a fixed test list can still be memorised, which we disclose too.",
    "s14": "GraderProof. Before your model learns to cheat, let it try. MIT licensed. Links are in the description.",
}


def dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    ]).decode().strip()
    return float(out)


def main() -> int:
    force = "--force" in sys.argv
    info = {}
    for cid, text in CUES.items():
        out = AUDIO / f"vo_{cid}.mp3"
        if force or not out.exists() or out.stat().st_size < 1500:
            subprocess.run(["speech", text, "--voice", VOICE, "--out", str(out)], check=True, timeout=240)
        info[cid] = round(dur(out), 3)
        print(f"{cid}: {info[cid]:.2f}s ({len(text.split())} words)")
    (AUDIO / "vo_durations.json").write_text(json.dumps(info, indent=1))
    print("total VO:", round(sum(info.values()), 2), "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
