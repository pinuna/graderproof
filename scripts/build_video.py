#!/usr/bin/env python3
"""Compose the GraderProof v1.3 demo video (2:40–2:55) with burned-in English captions.

    python3 scripts/build_video.py   ->  docs/demo/graderproof-demo-1080p.mp4

Pipeline: per-scene silent H.264 clips → concat → per-scene VO segments padded to
the scene length (sentences joined at generation time; caption cues from
video/audio/vo_cues.json) → concat → BGM bed → -14 LUFS loudness → master with
fade + ASS captions burned in (video/captions.ass, also written as captions.srt).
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
    ("img", ROOT / "docs/deck/slide-01.png", "s01", None),                 # title (v1.3)
    ("img", ROOT / "docs/deck/slide-02.png", "s02", None),                 # the problem
    ("img", ROOT / "docs/deck/slide-04.png", "s03", None),                 # hybrid architecture diagram
    ("img", ROOT / "docs/deck/slide-05.png", "s04", None),                 # audit → confirm → harden → re-run
    ("video", VIDEO / "raw/dash_tour.webm", "s05", 20.45),                 # live: 60-second 3-click tour
    ("video", VIDEO / "raw/dash_scanner.webm", "s06", 12.65),              # live: install-free scanner
    ("video", VIDEO / "raw/dash_mutation.webm", "s07", 12.45),             # live: mutation oracle
    ("video", VIDEO / "raw/dash_scale.webm", "s08", 13.10),                # live: 1,000-task batch
    ("img", ROOT / "docs/deck/slide-07.png", "s09", None),                 # validation: core/holdout/ext03/CI/tests
    ("video", VIDEO / "raw/terminal.webm", "s10", 16.55),                  # real CLI replay: audit/mutate/pytest/pip
    ("img", ROOT / "docs/deck/slide-09.png", "s11", None),                 # cost & scalability
    ("img", ROOT / "docs/deck/slide-10.png", "s12", None),                 # security boundary
    ("img", ROOT / "docs/deck/slide-12.png", "s13", None),                 # closing
]
PAD = 0.35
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


def ass_time(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def srt_time(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60); ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1; ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_caption(text: str, max_len: int = 92) -> list[str]:
    """Split one long sentence into two caption cards at a natural break near the middle."""
    if len(text) <= max_len:
        return [text]
    mid = len(text) / 2
    best = None
    for i, ch in enumerate(text):
        if ch in ",;:—" and 20 < i < len(text) - 20:
            # break AFTER the punctuation / dash
            j = i + 1
            while j < len(text) and text[j] == " ":
                j += 1
            score = abs(i - mid)
            if best is None or score < best[0]:
                best = (score, j)
        elif ch == "." and i + 1 < len(text) and text[i + 1] == " " and 20 < i < len(text) - 20:
            score = abs(i - mid)
            if best is None or score < best[0]:
                best = (score, i + 1)
    if best is None:
        # fall back to the space closest to the middle
        sp = text.rfind(" ", 0, int(mid) + 1)
        cut = sp if sp > 0 else int(mid)
        return [text[:cut].strip(), text[cut:].strip()]
    cut = best[1]
    return [text[:cut].strip(), text[cut:].strip()]


def build_captions(vo_cues: dict, starts: dict) -> tuple[Path, Path, int]:
    """Write video/captions.ass (burned in) and video/captions.srt (same cues)."""
    ass_head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Cap,Liberation Sans,44,&H00FFFFFF,&H000000FF,&H4D000000,&H80000000,0,0,0,0,100,100,0,0,3,7,0,2,150,150,46,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events, srt, n = [], [], 0
    for cid, cues in vo_cues.items():
        base = starts[cid] + LEAD
        for start_rel, cue_dur, text in cues:
            parts = split_caption(text)
            if len(parts) == 1:
                spans = [(start_rel, cue_dur, parts[0])]
            else:
                total_chars = sum(len(p) for p in parts)
                spans = []
                t = start_rel
                for p in parts:
                    d = cue_dur * len(p) / total_chars
                    spans.append((t, d, p))
                    t += d
            for t0, d, p in spans:
                a, b = base + t0, base + t0 + d
                txt_ass = p.replace("{", "(").replace("}", ")")
                events.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{txt_ass}")
                n += 1
                srt.append(f"{n}\n{srt_time(a)} --> {srt_time(b)}\n{p}\n")
    ass_path = VIDEO / "captions.ass"
    srt_path = VIDEO / "captions.srt"
    ass_path.write_text(ass_head + "\n".join(events) + "\n", encoding="utf-8")
    srt_path.write_text("\n".join(srt), encoding="utf-8")
    return ass_path, srt_path, n


def main() -> int:
    vo_d = json.loads((AUDIO / "vo_durations.json").read_text())
    vo_cues = json.loads((AUDIO / "vo_cues.json").read_text())
    scenes = []
    for i, (kind, src, vo, fixed) in enumerate(SCENES, 1):
        vo_len = float(vo_d[vo])
        d = fixed if fixed is not None else round(vo_len + PAD, 2)
        if d < vo_len + LEAD + 0.15:
            d = round(vo_len + LEAD + 0.2, 2)
        scenes.append((i, kind, src, vo, d))
        print(f"scene {i:02d} {kind:5s} {vo} vo={vo_len:5.2f}s dur={d:5.2f}s  {src.name}")

    total_plan = sum(s[4] for s in scenes)
    print(f"planned total = {total_plan:.2f}s ({int(total_plan//60)}:{total_plan%60:05.2f})")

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
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(AUDIO / f"vo_{vo}.wav"),
                 "-af", af, "-t", f"{d:.2f}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(seg)])
            fh.write(f"file '{seg}'\n")
    voice = VIDEO / "voice_track.m4a"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_audio),
         "-c", "copy", str(voice)])

    total = dur(silent)
    print(f"video total = {total:.2f}s ({int(total//60)}:{total%60:05.2f})  voice = {dur(voice):.2f}s")

    # 3) captions (absolute times: scene starts + lead-in)
    starts, acc = {}, 0.0
    for i, kind, src, vo, d in scenes:
        starts[vo] = acc
        acc += d
    ass_path, srt_path, cue_n = build_captions(vo_cues, starts)
    print(f"captions: {cue_n} cues -> {ass_path.name}, {srt_path.name}")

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

    # 5) video fade + burned-in captions (subtitle filter runs after the fade, so captions stay crisp)
    fade_out_st = max(0.0, total - 0.9)
    vf = (f"fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out_st:.2f}:d=0.8,"
          f"subtitles={ass_path}:fontsdir=/usr/share/fonts/truetype/liberation")
    captioned = VIDEO / "video_captioned.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-vf", vf, "-an",
         "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-threads", "4", str(captioned)])

    # 6) mux (stream copy)
    master = OUT / "graderproof-demo-1080p.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(captioned), "-i", str(audio_final),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "copy", "-shortest",
         "-movflags", "+faststart", str(master)])
    print("master:", master, f"{master.stat().st_size/1e6:.1f} MB", f"{dur(master):.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
