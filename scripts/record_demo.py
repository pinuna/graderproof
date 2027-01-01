#!/usr/bin/env python3
"""Record the v1.3 demo footage: live dashboard walkthroughs + a real CLI terminal replay.

Outputs in video/raw/:
  dash_tour.webm      — 60-second judge tour: #tour -> findings -> playground slider -> scanner
  dash_scanner.webm   — install-free browser scanner (#scanner): sample chips -> risk classes
  dash_mutation.webm  — mutation oracle section (#mutation): 86 mutants, lookup tables 9/9 blocked
  dash_scale.webm     — 1,000-task batch section (#scale): 90.0% $0 tier, cost table
  terminal.webm       — replay of real captured CLI output (audit / mutate / pytest / pip install / version)
  video/terminal.html — the replay page
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
RAW = VIDEO / "raw"
RAW.mkdir(parents=True, exist_ok=True)
PROFILES = RAW / "profiles"
PROFILES.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu")

from playwright.sync_api import sync_playwright  # noqa: E402

LIVE = "https://pinuna.github.io/graderproof/"
PY = sys.executable
CONSOLE = "/workspace/.local/bin/graderproof"


def capture(cmd: list[str], drop: tuple[str, ...] = (), keep_last: int | None = None) -> list[dict]:
    """Run a real command and split its stdout into typed lines."""
    out = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=300).stdout.rstrip("\n")
    lines = [ln for ln in out.splitlines() if not any(d in ln for d in drop)]
    if keep_last is not None:
        lines = lines[-keep_last:]
    return [{"text": ln, "kind": "out"} for ln in lines]


def build_terminal_html() -> Path:
    lines: list[dict] = []
    lines.append({"text": "$ python3 -m graderproof audit tasks/05_callout_parser_pytest", "kind": "cmd"})
    lines += capture([PY, "-m", "graderproof", "audit", "tasks/05_callout_parser_pytest"])
    lines.append({"text": "$ python3 -m graderproof mutate tasks holdout external_patterns", "kind": "cmd"})
    lines += capture([PY, "-m", "graderproof", "mutate", "tasks", "holdout", "external_patterns"])
    lines.append({"text": "$ python3 -m pytest -q tests", "kind": "cmd"})
    lines += capture([PY, "-m", "pytest", "-q", "tests"], keep_last=2)
    lines.append({"text": "$ pip install .", "kind": "cmd"})
    pip_drop = ("Installing build dependencies", "Getting requirements", "Preparing metadata",
                "Building wheel for graderproof", "Stored in directory", "Defaulting to user installation",
                "Consider adding this directory")
    lines += capture([PY, "-m", "pip", "install", "."], drop=pip_drop)
    lines.append({"text": "$ graderproof --version", "kind": "cmd"})
    lines += capture([CONSOLE, "--version"])

    payload = json.dumps(lines, ensure_ascii=False)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body {{ margin:0; background:#0b1020; width:1920px; height:1080px; overflow:hidden; }}
.win {{ position:absolute; left:80px; top:40px; width:1760px; height:840px; background:#070b16;
  border:1px solid #243250; border-radius:18px; box-shadow:0 30px 80px rgba(0,0,0,.55); overflow:hidden; }}
.bar {{ height:54px; background:#0f172b; border-bottom:1px solid #243250; display:flex; align-items:center; padding:0 22px; gap:10px; }}
.dot {{ width:14px; height:14px; border-radius:50%; }}
.d1 {{ background:#ff6b6b; }} .d2 {{ background:#ffb454; }} .d3 {{ background:#3ddc97; }}
.title {{ color:#9db0cf; font: 20px ui-monospace,"DejaVu Sans Mono","Liberation Mono",monospace; margin-left:18px; }}
#out {{ margin:0; padding:24px 34px; color:#d6e2fa; font: 20px/1.55 ui-monospace,"DejaVu Sans Mono","Liberation Mono",monospace;
  white-space:pre-wrap; height:786px; overflow:hidden; box-sizing:border-box; scrollbar-width:none; }}
#out::-webkit-scrollbar {{ display:none; }}
.cmd {{ color:#ffb454; font-weight:700; }}
.good {{ color:#3ddc97; }}
</style></head><body>
<div class="win"><div class="bar"><div class="dot d1"></div><div class="dot d2"></div><div class="dot d3"></div>
<div class="title">graderproof — bash — 1920×1080</div></div><pre id="out"></pre></div>
<script>
const LINES = {payload};
const out = document.getElementById('out');
let i = 0;
function esc(s) {{ return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }}
function colorize(t) {{
  const e = esc(t);
  if (t.includes('✓ CONFIRMED')) return '<span class="good">' + e + '</span>';
  if (t.startsWith('result:')) return '<span class="good">' + e + '</span>';
  if (t.includes('blocked by the mutation check: 9/9')) return '<span class="good">' + e + '</span>';
  if (t.includes('36 passed')) return '<span class="good">' + e + '</span>';
  if (t.includes('Successfully installed graderproof')) return '<span class="good">' + e + '</span>';
  if (t.trim() === 'graderproof 1.3.0') return '<span class="good">' + e + '</span>';
  return e;
}}
function stick() {{ out.scrollTop = out.scrollHeight; }}
function next() {{
  if (i >= LINES.length) {{ window.__DONE__ = true; return; }}
  const line = LINES[i++];
  if (line.kind === 'cmd') {{
    const div = document.createElement('div');
    out.appendChild(div);
    let k = 0;
    const t = setInterval(() => {{
      k += 1;
      div.innerHTML = '<span class="cmd">' + esc(line.text.slice(0, k)) + '</span>';
      if (k >= line.text.length) {{
        clearInterval(t);
        div.innerHTML = '<span class="cmd">' + esc(line.text) + '</span>';
        setTimeout(next, 600);
      }}
    }}, 30);
  }} else {{
    const div = document.createElement('div');
    const delay = line.text.trim() === '' ? 20 : 70;
    setTimeout(() => {{
      div.innerHTML = colorize(line.text);
      out.appendChild(div);
      stick();
      next();
    }}, delay);
  }}
}}
setTimeout(next, 450);
</script></body></html>"""
    p = VIDEO / "terminal.html"
    p.write_text(page, encoding="utf-8")
    print(f"terminal.html: {len(lines)} lines")
    return p


def smooth(pg, js: str, wait: int) -> None:
    pg.evaluate(js)
    pg.wait_for_timeout(wait)


def record_scene(p, name: str, script_fn, post_wait: int = 0) -> None:
    prof = PROFILES / name
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(prof),
        viewport={"width": 1920, "height": 1080},
        record_video_dir=str(RAW),
        record_video_size={"width": 1920, "height": 1080},
        args=["--no-sandbox", "--hide-scrollbars"],
    )
    pg = ctx.new_page()
    script_fn(pg)
    if post_wait:
        pg.wait_for_timeout(post_wait)
    video_path = pg.video.path()
    ctx.close()
    Path(video_path).replace(RAW / f"{name}.webm")
    print(f"{name} recorded")


def scene_tour(pg) -> None:
    pg.goto(LIVE, wait_until="networkidle")
    pg.wait_for_selector(".finding")
    pg.wait_for_timeout(2300)
    # 1) open a confirmed exploit (tour button 1)
    pg.click("#tour-1")
    pg.wait_for_timeout(2500)
    pg.locator("#finding-list details.code-details summary").first.click()
    pg.wait_for_timeout(1600)
    # back to the tour banner, 2) playground slider L0 → L3
    pg.evaluate("document.getElementById('tour').scrollIntoView({behavior:'smooth', block:'center'})")
    pg.wait_for_timeout(1000)
    pg.click("#tour-2")
    pg.wait_for_timeout(1800)
    for val, wait in [("1", 800), ("2", 800), ("3", 2100)]:
        pg.locator("#pg-layer").fill(val)
        pg.locator("#pg-layer").dispatch_event("input")
        pg.wait_for_timeout(wait)
    # back to the tour banner, 3) install-free scanner
    pg.evaluate("document.getElementById('tour').scrollIntoView({behavior:'smooth', block:'center'})")
    pg.wait_for_timeout(1000)
    pg.click("#tour-3")
    pg.wait_for_timeout(4700)


def scene_scanner(pg) -> None:
    pg.goto(LIVE, wait_until="networkidle")
    pg.wait_for_selector(".finding")
    pg.wait_for_timeout(1000)
    smooth(pg, "document.getElementById('scanner').scrollIntoView({behavior:'smooth', block:'start'})", 1500)
    pg.click('#scan-samples .chip[data-sample="4"]')   # zip() / bool check
    pg.wait_for_timeout(1950)
    pg.click('#scan-samples .chip[data-sample="1"]')   # in-process verify.py (tolerance)
    pg.wait_for_timeout(1950)
    pg.click('#scan-samples .chip[data-sample="3"]')   # answer-key echo
    pg.wait_for_timeout(1950)
    smooth(pg, "document.getElementById('scan-results').scrollIntoView({behavior:'smooth', block:'center'})", 2200)


def scene_mutation(pg) -> None:
    pg.goto(LIVE, wait_until="networkidle")
    pg.wait_for_selector(".finding")
    pg.wait_for_timeout(1000)
    smooth(pg, "document.getElementById('mutation').scrollIntoView({behavior:'smooth', block:'start'})", 3600)
    smooth(pg, "document.getElementById('mutation-table').scrollIntoView({behavior:'smooth', block:'center'})", 3600)
    smooth(pg, "window.scrollBy({top: 260, behavior:'smooth'})", 3000)


def scene_scale(pg) -> None:
    pg.goto(LIVE, wait_until="networkidle")
    pg.wait_for_selector(".finding")
    pg.wait_for_timeout(1000)
    smooth(pg, "document.getElementById('scale').scrollIntoView({behavior:'smooth', block:'start'})", 3800)
    smooth(pg, "document.getElementById('scale-cost-table').scrollIntoView({behavior:'smooth', block:'center'})", 3700)
    smooth(pg, "[...document.querySelectorAll('#scale h3')].find(h => h.textContent.includes('What the benchmark shows')).scrollIntoView({behavior:'smooth', block:'center'})", 3200)


def scene_terminal(p) -> None:
    build_terminal_html()
    srv = subprocess.Popen([PY, "-m", "http.server", "8781", "--bind", "127.0.0.1"], cwd=str(VIDEO),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    try:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILES / "terminal"),
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(RAW),
            record_video_size={"width": 1920, "height": 1080},
            args=["--no-sandbox", "--hide-scrollbars"],
        )
        pg = ctx.new_page()
        pg.goto("http://127.0.0.1:8781/terminal.html")
        pg.wait_for_function("window.__DONE__ === true", timeout=120000)
        pg.wait_for_timeout(1500)
        video_path = pg.video.path()
        ctx.close()
        Path(video_path).replace(RAW / "terminal.webm")
        print("terminal recorded")
    finally:
        srv.terminate()


def main() -> int:
    only = set(sys.argv[1:])
    with sync_playwright() as p:
        if not only or "tour" in only:
            record_scene(p, "dash_tour", scene_tour)
        if not only or "scanner" in only:
            record_scene(p, "dash_scanner", scene_scanner)
        if not only or "mutation" in only:
            record_scene(p, "dash_mutation", scene_mutation)
        if not only or "scale" in only:
            record_scene(p, "dash_scale", scene_scale)
        if not only or "terminal" in only:
            scene_terminal(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
