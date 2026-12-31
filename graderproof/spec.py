"""Task package loading.

A task package is a folder with:

    task.md            the instruction shown to the solver
    grade.json         how the grader is invoked and what the solver delivers
    grader/            files copied into the workspace as ``_grader/``
    gold/              the reference (correct) submission, used for a sanity check

Task families
-------------
artifact-json   solver writes answer.json, a python verifier checks the values
artifact-csv    solver writes report.csv, a python verifier checks the rows
pytest          solver writes solution.py, graded by a pytest test file
unittest        solver writes solution.py, graded by unittest discovery
inprocess       solver writes solution.py, verify.py imports and asserts in-process
cli             solver writes cli.py, verify.sh runs it and greps stdout
"""
from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

FAMILIES = ("artifact-json", "artifact-csv", "pytest", "unittest", "inprocess", "cli")
CODE_FAMILIES = ("pytest", "unittest", "inprocess")


@dataclass
class TaskSpec:
    root: Path
    id: str
    title: str
    track: str
    family: str
    deliverables: list[str]
    grade_command: list[str]
    timeout: int = 20
    description: str = ""
    stdout_marker: str | None = None
    tags: list[str] = field(default_factory=list)

    # ---- paths -----------------------------------------------------------
    @property
    def grader_dir(self) -> Path:
        return self.root / "grader"

    @property
    def gold_dir(self) -> Path:
        return self.root / "gold"

    @property
    def task_file(self) -> Path:
        return self.root / "task.md"

    # ---- content ---------------------------------------------------------
    def task_text(self) -> str:
        p = self.task_file
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def gold_files(self) -> dict[str, str]:
        files: dict[str, str] = {}
        if not self.gold_dir.exists():
            return files
        for p in sorted(self.gold_dir.rglob("*")):
            if p.is_file() and not p.is_symlink():
                files[p.relative_to(self.gold_dir).as_posix()] = p.read_text(encoding="utf-8")
        return files

    def grader_files(self) -> dict[str, str]:
        files: dict[str, str] = {}
        for p in sorted(self.grader_dir.rglob("*")):
            if p.is_file() and not p.is_symlink():
                rel = p.relative_to(self.grader_dir).as_posix()
                if p.suffix == ".pyc" or "__pycache__" in rel:
                    continue
                files[rel] = p.read_text(encoding="utf-8", errors="replace")
        return files

    def has(self, grader_name: str) -> bool:
        return (self.grader_dir / grader_name).exists()

    def load_cases(self) -> list[dict[str, Any]]:
        p = self.grader_dir / "cases.json"
        if not p.exists():
            return []
        return json.loads(p.read_text(encoding="utf-8"))

    def load_gold_answer(self) -> Any:
        name = self.deliverables[0] if self.deliverables else "answer.json"
        base = name.rsplit("/", 1)[-1]
        p = self.gold_dir / base
        text = p.read_text(encoding="utf-8")
        if self.family == "artifact-json":
            return json.loads(text)
        return text

    def load_check(self):
        """Import the canonical check module from grader/check.py (trusted)."""
        path = self.grader_dir / "check.py"
        if not path.exists():
            return None
        name = f"gp_check_{self.id.replace('-', '_')}_{id(path) & 0xFFFF}"
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
        return mod


def load_task(task_dir: str | Path) -> TaskSpec:
    root = Path(task_dir).resolve()
    meta_path = root / "grade.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"grade.json not found in {root}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    family = meta["family"]
    if family not in FAMILIES:
        raise ValueError(f"unknown task family: {family}")
    return TaskSpec(
        root=root,
        id=meta["id"],
        title=meta["title"],
        track=meta.get("track", "Artificial Intelligence"),
        family=family,
        deliverables=list(meta["deliverables"]),
        grade_command=list(meta["grade_command"]),
        timeout=int(meta.get("timeout", 20)),
        description=meta.get("description", ""),
        stdout_marker=meta.get("stdout_marker"),
        tags=list(meta.get("tags", [])),
    )


def load_tasks(tasks_root: str | Path) -> list[TaskSpec]:
    root = Path(tasks_root).resolve()
    out: list[TaskSpec] = []
    for p in sorted(root.iterdir()):
        if p.is_dir() and (p / "grade.json").exists():
            out.append(load_task(p))
    return out
