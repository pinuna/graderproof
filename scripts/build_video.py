#!/usr/bin/env python3
"""Compose the GraderProof demo video from slides, screen recordings and VO cues.

    python3 scripts/build_video.py   ->  docs/demo/graderproof-demo-1080p.mp4

Pipeline: per-scene silent H.264 clips → concat → per-scene VO segments (with a
0.15 s lead-in and silence padding to the scene length) → concat → optional BGM
bed → -14 LUFS loudness → master + YouTube copy.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
AUDIO = VIDEO / "audio"
CLIPS = VIDEO / "clips"
OUT = ROOT / "docs" / "demo"
CLIPS.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1920, 1080, 30

# (kind, source, vo id, optional fixed duration)
SCENES = [
    ("img", ROOT / "docs/deck/slide-01.png", "s01", None),
    ("img", ROOT / "docs/deck/slide-02.png", "s02", None),
    ("img", ROOT / "docs/deck/slide-03.png", "s03", None),
    ("img", ROOT / "docs/deck/slide-04.png", "s04", None),
    ("img", ROOT / "docs/deck/slide-05.png", "s05", None),
    ("img", ROOT / "docs/deck/slide-06.png", "s06", None),
    ("img", ROOT / "docs/deck/slide-07.png", "s07", None),
    ("video", VIDEO / "raw/dashboard.webm", "s08", 16.0),
    ("video", VIDEO / "raw/terminal.webm", "s09", 13.0),
    ("img", ROOT / "docs/deck/slide-08.png", "s10", None),
    ("img", ROOT / "docs/deck/slide-09.png", "s11", None),
    ("img", ROOT / "docs/deck/slide-10.png", "s12", None),
    ("img", ROOT / "docs/deck/slide-11.png", "s13", None),
    ("img", ROOT / "docs/deck/slide-12.png", "s14", None),
]
PAD = 0.40
LEAD = 0.15


def run(cmd: list[str]) -> None:
    cp = subprocess.run(cmd, capture_output=True, text=True)
    if cp.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(cmd)}\n{cp.stderr[-1500:]}")


def dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    ]).decode().strip()
    return float(out)


def main() -> int:
    vo_d = json.loads((AUDIO / "vo_durations.json").read_text())
    scenes = []
    for i, (kind, src, vo, fixed) in enumerate(SCENES, 1):
        vo_len = float(vo_d[vo])
        d = fixed if fixed is not None else round(vo_len + PAD, 2)
        if d < vo_len + 0.1:
            d = round(vo_len + 0.1, 2)
        scenes.append((i, kind, src, vo, d))
        print(f"scene {i:02d} {kind:5s} {vo} vo={vo_len:5.2f}s dur={d:5.2f}s  {src.name}")

    # 1) video clips
    concat_list = VIDEO / "concat_video.txt"
    with concat_list.open("w") as fh:
        for i, kind, src, vo, d in scenes:
            clip = CLIPS / f"v{i:02d}.mp4"
            if kind == "img":
                vf = f"scale={W}:{H},format=yuv420p"
                cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS),
                       "-t", f"{d:.2f}", "-i", str(src), "-vf", vf,
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(FPS),
                       "-pix_fmt", "yuv420p", str(clip)]
            else:
                pad = max(0.0, d - dur(src) + 0.5)
                vf = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                      f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x0b1020,fps={FPS},"
                      f"tpad=stop_mode=clone:stop_duration={pad:.2f},format=yuv420p")
                cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-t", f"{d:.2f}",
                       "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                       "-r", str(FPS), "-pix_fmt", "yuv420p", str(clip)]
            run(cmd)
            fh.write(f"file '{clip}'\n")

    silent = VIDEO / "video_silent.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list),
         "-c", "copy", str(silent)])

    # 2) VO segments padded to scene lengths (with a small lead-in)
    concat_audio = VIDEO / "concat_audio.txt"
    with concat_audio.open("w") as fh:
        for i, kind, src, vo, d in scenes:
            seg = CLIPS / f"a{i:02d}.m4a"
            lead_ms = int(LEAD * 1000)
            af = f"aresample=48000,adelay={lead_ms}|{lead_ms},apad,atrim=0:{d:.2f},asetpts=N/SR/TB"
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(AUDIO / f"vo_{vo}.mp3"),
                 "-af", af, "-t", f"{d:.2f}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(seg)])
            fh.write(f"file '{seg}'\n")
    voice = VIDEO / "voice_track.m4a"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_audio),
         "-c", "copy", str(voice)])

    total = dur(silent)
    print(f"video total = {total:.2f}s ({int(total//60)}:{total%60:05.2f})  voice = {dur(voice):.2f}s")

    # 3) video fade (video only) — kept in its own pass to bound memory
    fade_out_st = max(0.0, total - 0.9)
    vfilter = f"fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out_st:.2f}:d=0.8"
    faded = VIDEO / "video_faded.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-vf", vfilter, "-an",
         "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-threads", "4", str(faded)])

    # 4) audio mix: VO + quiet BGM bed → -14 LUFS, 48 kHz AAC
    bgm = AUDIO / "bgm.mp3"
    audio_final = VIDEO / "audio_final.m4a"
    if bgm.exists():
        graph = ("[1:a]aformat=sample_rates=48000:channel_layouts=stereo,aresample=48000,volume=0.10,apad,"
                 f"atrim=0:{total:.2f}[bg];"
                 "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,aresample=48000[v];"
                 "[v][bg]amix=inputs=2:duration=first:normalize=0[mix];"
                 "[mix]loudnorm=I=-14:TP=-2.0:LRA=11,aresample=48000[a]")
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice), "-i", str(bgm),
             "-filter_complex", graph, "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(audio_final)])
    else:
        graph = "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,aresample=48000,loudnorm=I=-14:TP=-2.0:LRA=11,aresample=48000[a]"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice),
             "-filter_complex", graph, "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(audio_final)])

    # 5) mux (stream copy)
    master = OUT / "graderproof-demo-1080p.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(faded), "-i", str(audio_final),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "copy", "-shortest",
         "-movflags", "+faststart", str(master)])
    print("master:", master, f"{master.stat().st_size/1e6:.1f} MB", f"{dur(master):.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
