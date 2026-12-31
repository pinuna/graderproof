"""Small helpers shared across GraderProof."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

SAFE_REL_RE = re.compile(r"^[A-Za-z0-9_.\-/]+$")


class SubmissionError(ValueError):
    """Raised when a candidate submission describes an unsafe path or size."""


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_relpath(rel: str) -> str:
    """Validate a submission-relative path: no absolute paths, no traversal."""
    if not isinstance(rel, str) or not rel:
        raise SubmissionError("empty path")
    rel = rel.replace("\\", "/")
    if rel.startswith("/") or (len(rel) > 1 and rel[1] == ":"):
        raise SubmissionError(f"absolute path rejected: {rel!r}")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise SubmissionError(f"path traversal rejected: {rel!r}")
    if not parts or not SAFE_REL_RE.match("/".join(parts)):
        raise SubmissionError(f"unsafe path rejected: {rel!r}")
    return "/".join(parts)


def write_submission(root: Path, files: dict[str, str], max_bytes: int = 256_000) -> list[str]:
    """Write a {relative_path: text} map under root. Returns written paths."""
    written: list[str] = []
    total = 0
    for rel, content in files.items():
        rel = validate_relpath(rel)
        data = content.encode("utf-8") if isinstance(content, str) else bytes(content)
        total += len(data)
        if total > max_bytes:
            raise SubmissionError("submission exceeds size limit")
        dest = (root / rel).resolve()
        if root.resolve() not in dest.parents and dest != root.resolve():
            raise SubmissionError(f"path escapes workspace: {rel!r}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_symlink():
            dest.unlink()
        dest.write_bytes(data)
        written.append(rel)
    return written


def copy_tree(src: Path, dst: Path, max_bytes: int = 2_000_000) -> None:
    """Copy a grader directory (regular files only, no symlinks)."""
    total = 0
    for p in sorted(src.rglob("*")):
        if p.is_symlink() or not p.is_file():
            continue
        rel = p.relative_to(src)
        data = p.read_bytes()
        total += len(data)
        if total > max_bytes:
            raise SubmissionError("grader directory exceeds size limit")
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)


def make_tempdir(prefix: str = "gp_") -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix))


def rmtree_quiet(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def strict_json_loads(text: str) -> Any:
    """JSON with NaN/Infinity rejected (RFC 8259 strictness)."""
    def _reject(token: str):
        raise ValueError(f"non-finite JSON constant rejected: {token}")
    return json.loads(text, parse_constant=_reject)


def tail(text: str, n: int = 1200) -> str:
    text = text or ""
    return text if len(text) <= n else "…" + text[-n:]


def safe_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Minimal environment for hardened runs."""
    env = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": "/nonexistent",
        "LANG": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }
    if extra:
        env.update(extra)
    return env
