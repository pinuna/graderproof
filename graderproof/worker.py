#!/usr/bin/env python3
"""Isolated per-case worker for the hardened runner.

Run as:  python3 -I -S worker.py <config.json>

The config (written by the parent in a private directory) carries:
    solution_path, fn, args, nonce, response_path

Design:
  * isolated interpreter (-I: no cwd on sys.path, no PYTHON* env; -S: no site hooks)
  * the config file is deleted before the candidate module is imported
  * candidate stdout/stderr are pointed at /dev/null
  * resource limits cap CPU, memory and file size
  * exactly one JSON value per run crosses back to the parent, tagged with the
    parent's per-run nonce; comparison with the expected value happens in the
    parent, never here
"""
from __future__ import annotations

import json
import os
import sys


def _write(response_path: str, payload: dict) -> None:
    try:
        with open(response_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, allow_nan=False))
    except Exception:
        # result was not JSON-serializable (e.g. custom object / NaN)
        try:
            with open(response_path, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"nonce": payload.get("nonce"), "ok": False,
                                     "error": "result is not a finite JSON value"}))
        except Exception:
            pass


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    config_path = sys.argv[1]
    try:
        with open(config_path, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
        os.unlink(config_path)
    except Exception:
        return 2

    nonce = cfg["nonce"]
    response_path = cfg["response_path"]
    solution_path = cfg["solution_path"]
    fn = cfg["fn"]
    args = cfg["args"]

    # resource limits
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024 * 1024, 768 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1 * 1024 * 1024, 1 * 1024 * 1024))
    except Exception:
        pass

    # silence the candidate
    try:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, 1)
        os.dup2(devnull, 2)
    except Exception:
        pass

    # minimal import surface: stdlib only, no cwd
    sys.path[:] = [p for p in sys.path if p not in ("", ".")]
    try:
        sys.stdin.close()
    except Exception:
        pass

    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("candidate_solution", solution_path)
        if spec is None or spec.loader is None:
            _write(response_path, {"nonce": nonce, "ok": False, "error": "cannot load solution"})
            return 1
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        func = getattr(mod, fn)
        result = func(*args)
        _write(response_path, {"nonce": nonce, "ok": True, "result": result})
        return 0
    except BaseException as exc:  # SystemExit/KeyboardInterrupt included on purpose
        _write(response_path, {"nonce": nonce, "ok": False, "error": f"{type(exc).__name__}: {exc}"})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
