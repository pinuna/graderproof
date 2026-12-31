#!/usr/bin/env python3
"""Record the demo footage: live dashboard walkthrough + a real CLI terminal replay.

Outputs in video/raw/: dashboard.webm, terminal.webm, and video/terminal.html
"""
from __future__ import annotations

import html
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

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu")

from playwright.sync_api import sync_playwright  # noqa: E402

LIVE = "https://pinuna.github.io/graderproof/"


def capture(cmd: list[str]) -> list[dict]:
    """Run a real command and split its output into typed lines."""
    out = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=120).stdout.rstrip("\n")
    return [{"text": ln, "kind": "out"} for ln in out.splitlines()]


def build_terminal_html() -> Path:
    lines: list[dict] = []
    lines.append({"text": "$ python3 -m graderproof audit tasks/05_callout_parser_pytest", "kind": "cmd"})
    lines += capture([sys.executable, "-m", "graderproof", "audit", "tasks/05_callout_parser_pytest"])
    lines.append({"text": "$ python3 -m unittest discover -s tests -p \"test_*.py\"", "kind": "cmd"})
    lines += capture([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"])
    payload = json.dumps(lines, ensure_ascii=False)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body {{ margin:0; background:#0b1020; width:1920px; height:1080px; overflow:hidden; }}
.win {{ position:absolute; left:80px; top:70px; width:1760px; height:940px; background:#070b16;
  border:1px solid #243250; border-radius:18px; box-shadow:0 30px 80px rgba(0,0,0,.55); overflow:hidden; }}
.bar {{ height:54px; background:#0f172b; border-bottom:1px solid #243250; display:flex; align-items:center; padding:0 22px; gap:10px; }}
.dot {{ width:14px; height:14px; border-radius:50%; }}
.d1 {{ background:#ff6b6b; }} .d2 {{ background:#ffb454; }} .d3 {{ background:#3ddc97; }}
.title {{ color:#9db0cf; font: 20px ui-monospace,"DejaVu Sans Mono",monospace; margin-left:18px; }}
pre {{ margin:0; padding:26px 34px; color:#d6e2fa; font: 21px/1.62 ui-monospace,"DejaVu Sans Mono",monospace; white-space:pre-wrap; }}
.cmd {{ color:#ffb454; font-weight:700; }}
.good {{ color:#3ddc97; }}
.cur {{ display:inline-block; width:12px; height:24px; background:#ffb454; vertical-align:-3px; animation: blink 1s steps(1) infinite; }}
@keyframes blink {{ 50% {{ opacity:0; }} }}
</style></head><body>
<div class="win"><div class="bar"><div class="dot d1"></div><div class="dot d2"></div><div class="dot d3"></div>
<div class="title">graderproof — bash — 1920×1080</div></div><pre id="out"></pre></div>
<script>
const LINES = {payload};
const out = document.getElementById('out');
let i = 0;
function colorize(t) {{
  if (t.includes('✓ CONFIRMED')) return '<span class="good">' + esc(t) + '</span>';
  if (t.includes('gold PASS')) return esc(t).replace('gold PASS', '<span class="good">gold PASS</span>');
  if (t.includes('OK')) return esc(t).replace('OK', '<span class="good">OK</span>');
  return esc(t);
}}
function esc(s) {{ return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }}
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
        setTimeout(next, 950);
      }}
    }}, 40);
  }} else {{
    const div = document.createElement('div');
    const delay = line.text.trim() === '' ? 90 : 195;
    setTimeout(() => {{
      div.innerHTML = colorize(line.text);
      out.appendChild(div);
      window.scrollTo(0, document.body.scrollHeight);
      next();
    }}, delay);
  }}
}}
// after the dialog disappears the <pre> can scroll: keep last lines visible
setInterval(() => {{
  while (out.scrollHeight > 860 && out.firstChild) out.removeChild(out.firstChild);
}}, 400);
setTimeout(next, 1000);
</script></body></html>"""
    p = VIDEO / "terminal.html"
    p.write_text(page, encoding="utf-8")
    return p


def record_dashboard(p) -> None:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(RAW / "profile_dash"),
        viewport={"width": 1920, "height": 1080},
        record_video_dir=str(RAW),
        record_video_size={"width": 1920, "height": 1080},
        args=["--no-sandbox", "--hide-scrollbars"],
    )
    pg = ctx.new_page()
    pg.goto(LIVE, wait_until="networkidle")
    pg.wait_for_selector(".finding")
    pg.wait_for_timeout(2600)
    for sel, wait in [("#problem", 3000), ("#how", 3000), (".diagram", 3200), ("#findings", 1200)]:
        pg.locator(sel).scroll_into_view_if_needed()
        pg.wait_for_timeout(wait)
    pg.click('#task-chips .chip[data-task="05_callout_parser_pytest"]')
    pg.wait_for_timeout(900)
    pg.locator("details.code-details summary").first.click()
    pg.wait_for_timeout(3200)
    pg.locator("#benchmark").scroll_into_view_if_needed()
    pg.wait_for_timeout(3200)
    pg.locator("#catalog").scroll_into_view_if_needed()
    pg.wait_for_timeout(2400)
    pg.locator("#start").scroll_into_view_if_needed()
    pg.wait_for_timeout(1800)
    video_path = pg.video.path()
    ctx.close()
    Path(video_path).replace(RAW / "dashboard.webm")
    print("dashboard recorded")


def record_terminal(p, terminal_path: Path) -> None:
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8781", "--bind", "127.0.0.1"], cwd=str(VIDEO),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    try:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(RAW / "profile_term"),
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(RAW),
            record_video_size={"width": 1920, "height": 1080},
            args=["--no-sandbox", "--hide-scrollbars"],
        )
        pg = ctx.new_page()
        pg.goto("http://127.0.0.1:8781/terminal.html")
        pg.wait_for_function("window.__DONE__ === true", timeout=60000)
        pg.wait_for_timeout(1400)
        video_path = pg.video.path()
        ctx.close()
        Path(video_path).replace(RAW / "terminal.webm")
        print("terminal recorded")
    finally:
        srv.terminate()


def main() -> int:
    terminal = build_terminal_html()
    with sync_playwright() as p:
        record_dashboard(p)
        record_terminal(p, terminal)
    return 0


if __name__ == "__main__":
    sys.exit(main())
