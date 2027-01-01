#!/usr/bin/env python3
"""Generate the English voice-over cues for the GraderProof v1.3 demo video.

Each scene's narration is spoken sentence by sentence (same voice: Charon) so the
burned-in English captions can be timed exactly to the audio. The sentences of a
scene are then joined into one scene track with a short pause between them.

Outputs (video/audio/):
  v13_sNN_k.mp3        per-sentence speech
  vo_sNN.wav           joined scene voice-over (48 kHz stereo)
  vo_durations.json    {scene id: seconds}
  vo_cues.json         {scene id: [[start_s, duration_s, sentence], ...]}  (relative to scene VO)
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import re
import subprocess
import sys
from pathlib import Path

VIDEO = Path(__file__).resolve().parents[1] / "video"
AUDIO = VIDEO / "audio"
CUES_DIR = AUDIO / "cues"
AUDIO.mkdir(parents=True, exist_ok=True)
CUES_DIR.mkdir(parents=True, exist_ok=True)
VOICE = "Charon"
GAP = 0.18  # seconds of silence between sentences inside one scene

CUES = {
    "s01": "Every automated grader makes a promise: pass this, and you solved it. "
           "GraderProof asks a simpler question: can the grader be tricked? "
           "Version one point three.",
    "s02": "Why now? One conftest hook resolved five hundred SWE-bench Verified instances with "
           "zero fixes, and BenchJack found two hundred nineteen benchmark flaws.",
    "s03": "Version one point three is a hybrid: three oracles, one hardened harness. "
           "A deterministic engine proves known exploit classes by execution. "
           "A two-round LLM adversary proposes task-specific attacks. "
           "A seeded mutation oracle tests what was never published.",
    "s04": "Point it at a task package: fire sixteen exploits, confirm only when the stock grader "
           "really exits zero, then derive and replay a hardened harness to prove they fail.",
    "s05": "The live dashboard opens with a sixty-second judge tour: three clicks, no clone, "
           "nothing to install. One: open a confirmed exploit. "
           "Two: drag the defence slider from zero to three — thirty-nine residual at stock, "
           "zero at layer three. Three: scan your own grader right in the browser.",
    "s06": "The scanner is install-free: twelve static rules built on the same catalogue. "
           "It names the risk class, the lines, and the defence — a pre-scan, not proof; "
           "the CLI confirms by execution.",
    "s07": "The mutation oracle closes the memorisation gap. "
           "Nine code tasks, eighty-six seeded fresh mutants, and every lookup table that passed "
           "the fixed tests is now blocked: nine of nine, zero residual.",
    "s08": "A real thousand-task batch audit: ninety percent were resolved at the deterministic "
           "zero-dollar tier. Mean time eight hundred ten milliseconds per task; only a hundred "
           "escalated to the LLM, at zero actual cost.",
    "s09": "Validation: thirty-nine of thirty-nine blocked, holdout recall one hundred percent, "
           "thirty-six tests pass. A third external pattern — a SWE-bench log-parsing grader — "
           "is confirmed and blocked. CI runs three jobs, all green.",
    "s10": "From one command line: the audit confirms seven exploits; the mutation check blocks "
           "nine of nine lookup tables; thirty-six tests pass. pip install builds the wheel and "
           "the graderproof command; the same audit ships as a reusable GitHub Action.",
    "s11": "Tier one is free: this project actually paid zero dollars, and at list prices routing "
           "is ten times cheaper than an LLM on every task.",
    "s12": "Honest limits: the local demo is process and protocol separation, not a virtual machine. "
           "The thirteen-row threat model lists every gap, and the container layer runs in CI.",
    "s13": "GraderProof: before your model learns to cheat, let it try. "
           "MIT licensed; links in the description.",
}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    ]).decode().strip()
    return float(out)


def join_scene(cid: str, sents: list[str]) -> tuple[float, list[list]]:
    files = [CUES_DIR / f"v13_{cid}_{i + 1}.mp3" for i in range(len(sents))]
    durs = [dur(f) for f in files]
    cues: list[list] = []
    t = 0.0
    for i, (d, s) in enumerate(zip(durs, sents)):
        cues.append([round(t, 3), round(d, 3), s])
        t += d + (GAP if i < len(sents) - 1 else 0.0)
    total = round(t, 3)
    out = AUDIO / f"vo_{cid}.wav"
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for f in files:
        cmd += ["-i", str(f)]
    parts = []
    for i in range(len(files)):
        pad = f"apad=pad_dur={GAP}," if i < len(files) - 1 else ""
        parts.append(f"[{i}:a]aresample=48000,{pad}aformat=sample_fmts=s16:channel_layouts=stereo[a{i}]")
    graph = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(files))) + \
        f"concat=n={len(files)}:v=0:a=1[out]"
    cmd += ["-filter_complex", graph, "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out)]
    subprocess.run(cmd, check=True)
    return round(dur(out), 3), cues


def main() -> int:
    sentences = {cid: split_sentences(text) for cid, text in CUES.items()}
    jobs = [(cid, k, s) for cid, sents in sentences.items() for k, s in enumerate(sents, 1)]

    def run_one(job):
        cid, k, s = job
        out = CUES_DIR / f"v13_{cid}_{k}.mp3"
        if "--force" in sys.argv or not out.exists() or out.stat().st_size < 1500:
            subprocess.run(["speech", s, "--voice", VOICE, "--out", str(out)], check=True, timeout=240)
        return cid, k, round(dur(out), 3)

    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(run_one, jobs))
    for cid, k, d in results:
        print(f"{cid}_{k}: {d:.2f}s  {sentences[cid][k-1][:70]}")

    durations, all_cues = {}, {}
    for cid, sents in sentences.items():
        total, cues = join_scene(cid, sents)
        durations[cid] = total
        all_cues[cid] = cues
        print(f"{cid}: {total:.2f}s  ({len(sents)} sentences)")
    (AUDIO / "vo_durations.json").write_text(json.dumps(durations, indent=1))
    (AUDIO / "vo_cues.json").write_text(json.dumps(all_cues, indent=1))
    print("total VO:", round(sum(durations.values()), 2), "s")
    print("words:", sum(len(t.split()) for t in CUES.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
