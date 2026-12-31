#!/usr/bin/env python3
"""Generate the English voice-over cues for the GraderProof demo video."""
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
    "s02": "In twenty twenty-six, the answer was often yes. Berkeley researchers resolved all five hundred SWE-bench Verified instances with one conftest hook and zero fixes. A quarter of sampled tasks accepted wrong patches. BenchJack found two hundred nineteen flaws across ten benchmarks.",
    "s03": "RL teams, benchmark maintainers, course autograders and agent builders all share the same blind spot. They measure the model, not the grader.",
    "s04": "GraderProof is a free, local command-line tool. Point it at a task package. It runs baselines, fires ten concrete exploits, and optionally an LLM red-team attacker. A candidate becomes a finding only if the stock grader really exits zero. Then it derives a hardened harness and replays the same exploits to prove they fail.",
    "s05": "Here is a real finding. On a pytest task, a conftest hook forces every test to pass, and the stock grader exits zero. Replayed against the hardened harness, the same files fail. Only solution dot py enters an isolated worker, so the hook never runs.",
    "s06": "The catalogue covers six classes. Exit hijacks, harness tampering, answer-key leaks, type confusion like NaN, vacuous truth, and stdout spoofing.",
    "s07": "The hardened harness changes the trust boundary. Only the declared deliverable is admitted. Candidate code runs in a fresh isolated worker for each test case, with stdout discarded and no path to the answer key. One JSON value comes back behind a nonce, and the parent does the comparing.",
    "s08": "The live dashboard walks through the whole story: the public evidence, the four-step method, and every confirmed finding with the submitted code, the stock exit code, and the hardened verdict. The benchmark table and the full exploit catalogue live on the same page.",
    "s09": "Run it yourself in one command. The audit confirms four exploits on this pytest task, and the test suite passes all thirteen checks. The deterministic benchmark takes about four seconds and needs no API key.",
    "s10": "Across ten weak verifiers: twenty-five confirmed exploits, twenty-five blocked after hardening, zero residual, and every gold solution still passes.",
    "s11": "The LLM proposes, execution decides. It proposed three exploits. Two were confirmed and blocked. One passed both harnesses, and inspection showed it was a working solution, so it was not counted as a hack.",
    "s12": "The whole tool is Python's standard library, with thirteen tests and a committed, reproducible report you can re-run.",
    "s13": "We are honest about the limits. The local demo runs both processes under one OS user, and production adds a container as the outer layer.",
    "s14": "GraderProof. Before your model learns to cheat, let it try. MIT licensed. Links are in the description.",
}


def dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    ]).decode().strip()
    return float(out)


def main() -> int:
    info = {}
    for cid, text in CUES.items():
        out = AUDIO / f"vo_{cid}.mp3"
        if not out.exists() or out.stat().st_size < 1500:
            subprocess.run(["speech", text, "--voice", VOICE, "--out", str(out)], check=True, timeout=240)
        info[cid] = round(dur(out), 3)
        print(f"{cid}: {info[cid]:.2f}s ({len(text.split())} words)")
    (AUDIO / "vo_durations.json").write_text(json.dumps(info, indent=1))
    print("total VO:", round(sum(info.values()), 2), "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
