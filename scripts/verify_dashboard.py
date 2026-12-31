#!/usr/bin/env python3
"""Local verify: serve the repo root, load the dashboard in Chromium, exercise the playground.

    python3 scripts/verify_dashboard.py [--live]

Without --live it serves the local repo folder. With --live it opens the GitHub Pages URL.
Writes screenshots to docs/screenshots/ (v1.2 set) and exits non-zero on any console error or
failed assertion.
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

        stats = page.locator("#hero-stats .stat").count()
        findings = page.locator("#finding-list .finding").count()
        pg_attacks = page.locator("#pg-attacks .pg-attack").count()
        ho_rows = page.locator("#holdout-table tbody tr[data-task]").count()
        tm_rows = page.locator("#threat-table tbody tr").count()
        print(f"hero stats={stats} findings={findings} pg_attacks={pg_attacks} holdout_rows={ho_rows} threat_rows={tm_rows}")
        assert stats >= 8 and findings >= 38 and pg_attacks >= 1 and ho_rows == 8 and tm_rows >= 12
        ho_stats = page.locator("#holdout-stats").inner_text()
        assert "100%" in ho_stats and "0" in ho_stats, ho_stats
        print("holdout stats:", ho_stats.replace("\n", " | ")[:220])

        # slider: L0 -> residual = all findings of the task; L3 -> residual 0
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
        print("readout L3:", read0.replace("\n", " | ")[:160])
        print("readout L0:", r0.replace("\n", " | ")[:160])
        print("readout L1:", r1.replace("\n", " | ")[:160])
        assert "· 0 residual" in r3
        assert "· 39 residual" in r0
        assert "· 30 residual" in r1

        # select 2nd task + 2nd attack
        page.locator("#pg-tasks .chip").nth(4).click()
        page.locator("#pg-attacks .pg-attack").nth(1).click()
        detail = page.locator("#pg-detail").inner_text()
        assert "L0" in detail and "L3" in detail
        page.locator("#pg-detail").scroll_into_view_if_needed()
        page.screenshot(path=str(shots / "09-playground.png"), full_page=False)

        # holdout row click
        page.locator("#holdout-table tbody tr[data-task]").nth(2).click()
        ho_detail = page.locator("#holdout-detail").inner_text()
        print("holdout detail sample:", ho_detail.replace("\n", " | ")[:140])
        assert "h03_shipment_rules_pytest" in ho_detail

        page.locator("#holdout").scroll_into_view_if_needed()
        page.screenshot(path=str(shots / "10-holdout.png"), full_page=False)
        page.locator("#boundary").scroll_into_view_if_needed()
        page.screenshot(path=str(shots / "11-boundary.png"), full_page=False)

        # section screenshots (v1.1 refresh)
        for sel, name in [("#benchmark", "07-benchmark-v12.png"), ("#findings", "02-findings-v12.png")]:
            page.locator(sel).scroll_into_view_if_needed()
            page.screenshot(path=str(shots / name), full_page=False)

        page.goto(url, wait_until="networkidle")
        page.wait_for_selector("#hero-stats .stat")
        page.screenshot(path=str(shots / "01-hero-v12.png"), full_page=False)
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
