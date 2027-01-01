#!/usr/bin/env python3
"""Local verify: serve the repo root, load the dashboard in Chromium, exercise v1.3 features.

    python3 scripts/verify_dashboard.py [--live]

Without --live it serves the local repo folder. With --live it opens the GitHub Pages URL.
Writes screenshots to docs/screenshots/ (v1.3 set) and exits non-zero on any console error or
failed assertion. Also checks the 360 px mobile viewport for horizontal overflow.
"""
from __future__ import annotations

import functools
import http.server
import os
import socketserver
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu")

from playwright.sync_api import sync_playwright  # noqa: E402


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main() -> int:
    live = "--live" in sys.argv
    shots = ROOT / "docs" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    server = None
    if live:
        url = "https://pinuna.github.io/graderproof/"
    else:
        handler = functools.partial(Quiet, directory=str(ROOT))
        socketserver.TCPServer.allow_reuse_address = True
        server = socketserver.TCPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{port}/index.html"

    errors: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.goto(url, wait_until="networkidle")
        page.wait_for_selector("#hero-stats .stat")
        page.wait_for_selector("#finding-list .finding")
        page.wait_for_selector("#ladder-table tbody tr[data-task]")
        page.wait_for_selector("#holdout-table tbody tr[data-task]")
        page.wait_for_selector("#threat-table tbody tr")
        page.wait_for_selector("#mutation-table tbody tr")
        page.wait_for_selector("#scale-cost-table tbody tr")

        stats = page.locator("#hero-stats .stat").count()
        findings = page.locator("#finding-list .finding").count()
        pg_attacks = page.locator("#pg-attacks .pg-attack").count()
        ho_rows = page.locator("#holdout-table tbody tr[data-task]").count()
        tm_rows = page.locator("#threat-table tbody tr").count()
        mut_rows = page.locator("#mutation-table tbody tr").count()
        cost_rows = page.locator("#scale-cost-table tbody tr").count()
        print(f"hero stats={stats} findings={findings} pg_attacks={pg_attacks} holdout_rows={ho_rows} "
              f"threat_rows={tm_rows} mutation_rows={mut_rows} cost_rows={cost_rows}")
        assert stats >= 10 and findings >= 38 and pg_attacks >= 1 and ho_rows == 8 and tm_rows >= 13
        assert mut_rows == 9 and cost_rows == 3
        ho_stats = page.locator("#holdout-stats").inner_text()
        assert "100%" in ho_stats and "0" in ho_stats, ho_stats
        mut_stats = page.locator("#mutation-stats").inner_text()
        assert "9/9" in mut_stats and "86" in mut_stats, mut_stats
        print("holdout stats:", ho_stats.replace("\n", " | ")[:200])
        print("mutation stats:", mut_stats.replace("\n", " | ")[:200])

        # ---- 60-second tour buttons (3 clicks)
        page.locator("#tour-1").click()
        page.wait_for_timeout(600)
        task_badges = page.locator("#finding-list .finding .badge.task").all_inner_texts()
        assert task_badges and all(b == "07_spec_classifier_inprocess" for b in task_badges), task_badges[:3]
        print("tour-1 -> findings filtered to task 07:", len(task_badges))
        page.locator("#tour-2").click()
        page.wait_for_timeout(600)
        assert page.locator("#pg-layer").input_value() == "0"
        assert "· 39 residual" in page.locator("#pg-layer-readout").inner_text()
        print("tour-2 -> slider set to L0 (39 residual)")
        page.locator("#tour-3").click()
        page.wait_for_timeout(600)
        scan_out = page.locator("#scan-results").inner_text()
        assert "conftest-force-pass" in scan_out and "risk pattern" in scan_out, scan_out[:200]
        print("tour-3 -> scanner ran sample 1, found:", scan_out.splitlines()[0][:80])

        # ---- reset findings filter, exercise the playground slider
        page.locator("#task-chips .chip").first.click()
        page.wait_for_timeout(200)
        read0 = page.locator("#pg-layer-readout").inner_text()
        page.locator("#pg-layer").fill("0")
        page.locator("#pg-layer").dispatch_event("input")
        r0 = page.locator("#pg-layer-readout").inner_text()
        page.locator("#pg-layer").fill("1")
        page.locator("#pg-layer").dispatch_event("input")
        r1 = page.locator("#pg-layer-readout").inner_text()
        page.locator("#pg-layer").fill("3")
        page.locator("#pg-layer").dispatch_event("input")
        r3 = page.locator("#pg-layer-readout").inner_text()
        print("readout L3:", read0.replace("\n", " | ")[:140])
        print("readout L0:", r0.replace("\n", " | ")[:140])
        print("readout L1:", r1.replace("\n", " | ")[:140])
        assert "· 0 residual" in r3
        assert "· 39 residual" in r0
        assert "· 30 residual" in r1

        # ---- scanner: custom paste + empty state
        page.locator("#scan-input").fill("def check(rows, expected):\n    for a, b in zip(rows, expected):\n        if a != b:\n            return False\n    return True\n")
        page.locator("#scan-run").click()
        scan_out2 = page.locator("#scan-results").inner_text()
        assert "zip-truncation" in scan_out2, scan_out2[:200]
        page.locator("#scan-input").fill("")
        page.locator("#scan-run").click()
        assert "Paste some grader code first" in page.locator("#scan-results").inner_text()
        print("scanner -> zip-truncation found; empty-state message OK")

        # ---- screenshots (v1.3 set)
        page.locator("#scanner").scroll_into_view_if_needed()
        page.locator("#scan-samples .chip").first.click()
        page.wait_for_timeout(200)
        page.locator("#scanner").screenshot(path=str(shots / "21-scanner-v13.png"))
        page.locator("#mutation").scroll_into_view_if_needed()
        page.locator("#mutation").screenshot(path=str(shots / "19-mutation-v13.png"))
        page.locator("#scale").scroll_into_view_if_needed()
        page.locator("#scale").screenshot(path=str(shots / "20-scale-v13.png"))
        page.locator("#hybrid-diagram").scroll_into_view_if_needed()
        page.locator("#hybrid-diagram").screenshot(path=str(shots / "18-hybrid-v13.png"))
        page.goto(url, wait_until="networkidle")
        page.wait_for_selector("#hero-stats .stat")
        page.locator("#tour").scroll_into_view_if_needed()
        page.screenshot(path=str(shots / "01-hero-v13.png"), full_page=False)
        page.locator("#tour").screenshot(path=str(shots / "17-tour-v13.png"))

        # ---- 360px mobile check: no horizontal overflow, console still clean
        mob = browser.new_page(viewport={"width": 360, "height": 740})
        mob.on("console", lambda m: errors.append(f"mobile console.{m.type}: {m.text}") if m.type == "error" else None)
        mob.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
        mob.goto(url, wait_until="networkidle")
        mob.wait_for_selector("#mutation-table tbody tr")
        mob.wait_for_selector("#scale-cost-table tbody tr")
        overflow = mob.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        print("mobile 360px scrollWidth/innerWidth:", overflow)
        assert overflow["sw"] <= overflow["iw"] + 1, overflow
        # the scanner and the tour work at 360px too
        mob.locator("#tour-3").click()
        mob.wait_for_timeout(500)
        assert "risk pattern" in mob.locator("#scan-results").inner_text()
        mob.locator("#hero-stats").scroll_into_view_if_needed()
        mob.screenshot(path=str(shots / "23-mobile-360-v13.png"), full_page=False)
        mob.close()
        browser.close()
    if server:
        server.shutdown()
    if errors:
        print("CONSOLE ERRORS:")
        for e in errors:
            print("  ", e)
        return 1
    print("dashboard OK, 0 console errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
