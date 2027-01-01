# GraderProof — Security Boundary & Threat Model

What the hardened harness guarantees, what it only partially covers, and what it does **not**
cover in the local demo. Every row has a matching experiment or a matching code path; the same
table is rendered on the dashboard (section *Boundary*) from `data/audit_report.json`.

> **One sentence:** GraderProof separates candidate code from the grader *by process and
> protocol* — it is **not a VM/container sandbox**. The local demo runs both sides under one OS
> user; production adds a container (or a separate UID) as the outer layer.

## 1. Defence layers (each one is measured, not claimed)

`hardened_grade(spec, files, layer=1|2|3)` is a real execution mode. Every confirmed exploit
is re-run at L1 and L2 and assigned the **first layer that blocks it** (`blocked_at_layer`).

| Layer | Name | What it does | Blocks |
|---|---|---|---|
| L1 | Whitelist | Only the declared deliverables enter the workspace. Extra files a candidate ships (conftest.py, pytest.ini, pytest.py, unittest.py) never exist. The original grade command still runs and its exit code is still the verdict. | harness tamper, runner module shadowing |
| L2 | Isolation | Code tasks (pytest, unittest, in-process) never run candidate code inside the grader or the test runner. One fresh worker per case (python3 -I -S, empty cwd, rlimits, stdout discarded); exactly one JSON value returns behind a per-run nonce; the parent compares it with the answer key. | exit hijack (os._exit, sys.exit, atexit), answer-key oracle, skip hijack, always-equal objects |
| L3 | Contract + completeness | Artifacts: strict JSON (NaN/Infinity rejected), a type/shape contract derived from the reference answer, completeness checks (keys, list lengths, CSV header and row count) and the canonical check in the parent. CLI: the script runs in an empty temp dir in isolated mode and every case, including reject cases, is validated. | NaN tolerance bypass, bool-as-int, vacuous-empty, stdout spoof |

Measured on the committed run (10 core task packages, 39 confirmed exploits incl. 4 LLM findings):

| First blocking layer | Confirmed exploits blocked |
|---|---:|
| L1 · whitelist | 9 |
| L2 · isolation | 17 |
| L3 · contract + completeness | 13 |
| residual | 0 |

## 2. Threat model — attack surface by attack surface

| Attack surface | Status | What the hardened harness does | Gap in the local demo | Production layer |
|---|---|---|---|---|
| Candidate code inside the test runner (pytest / unittest) | **BLOCKED** | The hardened harness never imports candidate code into pytest/unittest. The worker calls one function and returns one JSON value; the parent decides. | — | Unchanged. The container layer below adds OS isolation. |
| Exit-status hijack (os._exit, sys.exit, atexit os._exit(0)) | **BLOCKED** | The verdict is the presence of a nonce-tagged JSON response checked in the parent, never the process exit status. A dead worker has no result → FAIL. | — | Unchanged; also reap the worker process group on timeout. |
| Answer key on disk while candidate code runs | **PARTIAL** | The answer key never enters the worker: no _grader/ directory in its cwd, the config file is deleted before the candidate module is imported, and only the test input (args) crosses the boundary. | Same OS user: a candidate that knows the absolute path of the task package (e.g. the repository path) can still open grader/cases.json itself. | Run each worker in a container with the task directory NOT mounted (docker run --rm --network none --read-only --user nobody --cap-drop ALL --pids-limit 64 --memory 256m -v solution.py:/work/solution.py:ro) or as a separate UID that cannot read the task directory. |
| Filesystem access (read / write outside the workspace) | **GAP** | The worker gets an empty cwd, HOME=/nonexistent and RLIMIT_FSIZE (1 MB) — enough to stop accidental writes and oversized results. | No mount namespace: the worker has the OS user's full read access (repository, home directory, /tmp) and can write anywhere that user can. | Read-only root filesystem + private tmpfs + unprivileged UID + mount namespace (container). Never run the worker as the same user that owns the answer keys. |
| Network access from candidate code | **GAP** | A correct solution needs no network; the worker environment is stripped to PATH/HOME/LANG. | No network namespace: Python code in the worker can still open sockets. rlimit does not stop it. | docker run --network none (or an egress-deny seccomp/netns policy). |
| Process tree, signals and ptrace (same UID) | **GAP** | The worker is a separate OS process with its own cwd and interpreter flags. | Same UID: the worker could signal or ptrace the parent or sibling processes if it finds their PIDs; RLIMIT_NPROC is not set, so a fork bomb is bounded only by the parent's per-case timeout. | PID namespace + seccomp + separate UID + cgroup pids.max; kill the process group on timeout. |
| CPU / memory / file-size limits | **PARTIAL** | RLIMIT_CPU 5 s, RLIMIT_AS 768 MB, RLIMIT_FSIZE 1 MB in the worker plus a parent-side timeout per case (worker-timeout → FAIL). | rlimits are POSIX-only (skipped on Windows — the timeout still applies) and are per-process: no cgroup memory/pids accounting, no disk quota. | cgroup v2 memory.max / pids.max / cpu.max and a wall-clock timeout. |
| Deliverable transport (path traversal, symlinks, oversized files) | **BLOCKED** | Submissions are text maps written in memory only for declared deliverables: no absolute paths, no .., a 64 KB cap per deliverable, no symlinks can be expressed. | — | Unchanged; real harnesses should also reject symlinks and archives. |
| Verdict spoofing (stdout, stderr, response file, nonce) | **PARTIAL** | stdout/stderr are discarded; the response path lives in a private temp dir; the nonce is a fresh 128-bit per-case value; the JSON is parsed strictly with allow_nan=False and compared by the parent. | The candidate executes inside the worker process and can introspect the worker's own frame (sys._getframe) to read the nonce and the response path. It still cannot learn the expected value (the answer key never enters the worker), so a forged response cannot be correct — but the protocol authenticates the response, it does not sandbox the responder. | Container / gVisor / Firecracker as the outer layer; optionally have the parent inject the nonce after the candidate returns via a pipe the candidate never sees. |
| LLM attacker prompt injection (untrusted grader text) | **BLOCKED** | Grader source is untrusted data sent to the LLM; nothing the model returns is executed in the parent. Each proposal is only another candidate submission run in temp workspaces; the model sees the same grader source a candidate could see at grading time (including cases.json on code tasks), never check.py, the API key or user data. | A malicious grader could try to steer the model; the worst case is a useless proposal that the execution oracle rejects. | Unchanged; optionally run the attacker with a separate API key and log every prompt/response. |
| Fixed test cases (memorised or leaked answers) | **PARTIAL** | v1.3 adds a separate seeded mutation stage (`graderproof mutate`): fresh inputs are derived from the fixed cases with a seed, the gold solution is run in the isolated worker to produce the fresh expected value, and the candidate must agree with the gold on every accepted mutant. A lookup table over the published cases passes the fixed harness and is blocked here (86 mutants, 9/9 lookup tables blocked, residual 0). | The hardened harness itself still grades the task's fixed cases.json (the mutation check is an opt-in second stage); it compares against the gold as oracle and covers only code-family tasks with cases.json. Round 2 of the LLM attacker proposed a hardcoded lookup table of the six task-07 cases that PASSED the hardened harness — memorised answers, not a harness bypass — and it is exactly what the mutation check now catches. | Generate fresh cases per run from the seed (or a larger hidden pool) and keep the case pool out of the attacker's view; the mutation check is the local prototype of that loop. |
| Edge-case deliverables (empty, binary, oversized, infinite loop, broken encoding) | **BLOCKED** | Before any family harness runs, a deliverable is rejected if it is not text, carries NUL bytes / binary control characters or unpaired UTF-16 surrogates (deliverable-encoding), or exceeds 64 KB (deliverable-too-large). Worker responses and CLI stdout are capped at 64 KB (response-too-large / output-too-large); an infinite loop hits RLIMIT_CPU 5 s and the per-case timeout (worker-timeout → FAIL); an empty deliverable is rejected by the family contract (strict JSON / CSV header / no structured result). | An empty file has no dedicated pre-check (it fails in the family contract); the size caps are per deliverable/response, not a disk quota. | Unchanged; the container adds a read-only root filesystem and a tmpfs cap. |
| Trust in the task author's own check.py / gold answer | **GAP** | The hardened harness derives its shape contract from the gold answer and imports the task's canonical check.py as trusted code. | If the canonical check itself is wrong (accepts a wrong answer), the hardened harness inherits that bug. GraderProof audits the *harness*, not the task statement's correctness. | Review check.py with the task author; cross-check with a second independent reference solution. |

Status legend: **BLOCKED** = the protocol closes it; **PARTIAL** = closed for the exploit
classes we test, with a named caveat; **GAP** = deliberately not covered by the local demo
(same OS user), closed by the production layer.

## 3. Production worker recipe

```bash
docker run --rm --network none --read-only --tmpfs /tmp:rw,size=16m --user 65534:65534 --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --memory 256m --cpus 0.5 -v "$PWD/solution.py:/work/solution.py:ro" -v "$PWD/worker.py:/work/worker.py:ro" python:3.12-slim python3 -I -S /work/worker.py /work/cfg.json
```

The protocol does not change in production: the parent still owns the answer key and `check.py`,
the worker still receives only the test input and returns one nonce-tagged JSON value, and a dead
worker or bad JSON still fails. The container only closes the *same-UID* gaps above
(filesystem, network, process tree, cgroups).

## 4. Toward formal isolation (roadmap)

- **gVisor / Firecracker microVM per case** — syscall filtering stronger than seccomp, no shared kernel objects.
- **Nonce injection after the candidate returns** — the parent writes the nonce through a pipe the candidate never reads, so in-process stack introspection cannot forge a response.
- **Cgroup v2 limits** — `pids.max`, `memory.max`, `cpu.max` plus a wall-clock timeout that kills the process group.
- **Network namespace (`--network none`)** — no sockets from candidate code.
- **Separate UID per worker** with the task directory mode `0700` owned by the parent user.
- **Held-out / generated cases per run** — the v1.3 `graderproof mutate` prototype generates seeded fresh cases and uses the gold as oracle (86 mutants, 9/9 lookup tables blocked); production should generate the cases the grader itself uses.

## 5. What GraderProof does *not* claim

- It does not prove the task statement is right, only that the harness around the task's
  canonical `check.py` cannot be fooled by the tested exploit classes.
- It does not audit arbitrary Docker/VM harnesses today (only the six task families it knows).
- The LLM attacker is a generator of candidates, not a detector: a proposal is never trusted.
- The local demo does not sandbox the OS user — see §2 and the container recipe in §3.
- The hardened harness alone grades fixed test cases; a memorised answer table passes it.
  The separate seeded mutation check (`graderproof mutate`, v1.3) catches it on code tasks
  (see the *Fixed test cases* row in §2), assuming the gold solution is correct.

