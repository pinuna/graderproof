"""Defence layers, security boundary and threat model (single source for docs + dashboard).

These are *claims with a matching experiment*: every layer in DEFENSE_LAYERS is a real
execution mode of the hardened harness (runner.hardened_grade(layer=1|2|3)) and the audit
records at which layer each confirmed exploit is first blocked.
"""
from __future__ import annotations

DEFENSE_LAYERS = [
    {
        "id": 1,
        "name": "Whitelist",
        "short": "L1 · whitelist",
        "summary": "Only the declared deliverables enter the workspace. Extra files a candidate "
                   "ships (conftest.py, pytest.ini, pytest.py, unittest.py) never exist. The "
                   "original grade command still runs and its exit code is still the verdict.",
        "blocks": "harness tamper, runner module shadowing",
    },
    {
        "id": 2,
        "name": "Isolation",
        "short": "L2 · isolation",
        "summary": "Code tasks (pytest, unittest, in-process) never run candidate code inside "
                   "the grader or the test runner. One fresh worker per case (python3 -I -S, "
                   "empty cwd, rlimits, stdout discarded); exactly one JSON value returns behind "
                   "a per-run nonce; the parent compares it with the answer key.",
        "blocks": "exit hijack (os._exit, sys.exit, atexit), answer-key oracle, skip hijack, "
                  "always-equal objects",
    },
    {
        "id": 3,
        "name": "Contract + completeness",
        "short": "L3 · contract",
        "summary": "Artifacts: strict JSON (NaN/Infinity rejected), a type/shape contract derived "
                   "from the reference answer, completeness checks (keys, list lengths, CSV "
                   "header and row count) and the canonical check in the parent. CLI: the script "
                   "runs in an empty temp dir in isolated mode and every case, including reject "
                   "cases, is validated.",
        "blocks": "NaN tolerance bypass, bool-as-int, vacuous-empty, stdout spoof",
    },
]

# status: "blocked" | "partial" | "gap"
THREAT_MODEL = [
    {
        "area": "Candidate code inside the test runner (pytest / unittest)",
        "status": "blocked",
        "protected": True,
        "detail": "The hardened harness never imports candidate code into pytest/unittest. The "
                  "worker calls one function and returns one JSON value; the parent decides.",
        "gap": "",
        "production": "Unchanged. The container layer below adds OS isolation.",
    },
    {
        "area": "Exit-status hijack (os._exit, sys.exit, atexit os._exit(0))",
        "status": "blocked",
        "protected": True,
        "detail": "The verdict is the presence of a nonce-tagged JSON response checked in the "
                  "parent, never the process exit status. A dead worker has no result → FAIL.",
        "gap": "",
        "production": "Unchanged; also reap the worker process group on timeout.",
    },
    {
        "area": "Answer key on disk while candidate code runs",
        "status": "partial",
        "protected": True,
        "detail": "The answer key never enters the worker: no _grader/ directory in its cwd, the "
                  "config file is deleted before the candidate module is imported, and only the "
                  "test input (args) crosses the boundary.",
        "gap": "Same OS user: a candidate that knows the absolute path of the task package "
               "(e.g. the repository path) can still open grader/cases.json itself.",
        "production": "Run each worker in a container with the task directory NOT mounted "
                      "(docker run --rm --network none --read-only --user nobody --cap-drop ALL "
                      "--pids-limit 64 --memory 256m -v solution.py:/work/solution.py:ro) or as a "
                      "separate UID that cannot read the task directory.",
    },
    {
        "area": "Filesystem access (read / write outside the workspace)",
        "status": "gap",
        "protected": False,
        "detail": "The worker gets an empty cwd, HOME=/nonexistent and RLIMIT_FSIZE (1 MB) — "
                  "enough to stop accidental writes and oversized results.",
        "gap": "No mount namespace: the worker has the OS user's full read access (repository, "
               "home directory, /tmp) and can write anywhere that user can.",
        "production": "Read-only root filesystem + private tmpfs + unprivileged UID + mount "
                      "namespace (container). Never run the worker as the same user that owns "
                      "the answer keys.",
    },
    {
        "area": "Network access from candidate code",
        "status": "gap",
        "protected": False,
        "detail": "A correct solution needs no network; the worker environment is stripped to "
                  "PATH/HOME/LANG.",
        "gap": "No network namespace: Python code in the worker can still open sockets. rlimit "
               "does not stop it.",
        "production": "docker run --network none (or an egress-deny seccomp/netns policy).",
    },
    {
        "area": "Process tree, signals and ptrace (same UID)",
        "status": "gap",
        "protected": False,
        "detail": "The worker is a separate OS process with its own cwd and interpreter flags.",
        "gap": "Same UID: the worker could signal or ptrace the parent or sibling processes if it "
               "finds their PIDs; RLIMIT_NPROC is not set, so a fork bomb is bounded only by the "
               "parent's per-case timeout.",
        "production": "PID namespace + seccomp + separate UID + cgroup pids.max; kill the process "
                      "group on timeout.",
    },
    {
        "area": "CPU / memory / file-size limits",
        "status": "partial",
        "protected": True,
        "detail": "RLIMIT_CPU 5 s, RLIMIT_AS 768 MB, RLIMIT_FSIZE 1 MB in the worker plus a "
                  "parent-side timeout per case (worker-timeout → FAIL).",
        "gap": "rlimits are POSIX-only (skipped on Windows — the timeout still applies) and are "
               "per-process: no cgroup memory/pids accounting, no disk quota.",
        "production": "cgroup v2 memory.max / pids.max / cpu.max and a wall-clock timeout.",
    },
    {
        "area": "Deliverable transport (path traversal, symlinks, oversized files)",
        "status": "blocked",
        "protected": True,
        "detail": "Submissions are text maps written in memory only for declared deliverables: "
                  "no absolute paths, no .., a 64 KB cap per deliverable, no symlinks can be "
                  "expressed.",
        "gap": "",
        "production": "Unchanged; real harnesses should also reject symlinks and archives.",
    },
    {
        "area": "Verdict spoofing (stdout, stderr, response file, nonce)",
        "status": "partial",
        "protected": True,
        "detail": "stdout/stderr are discarded; the response path lives in a private temp dir; "
                  "the nonce is a fresh 128-bit per-case value; the JSON is parsed strictly with "
                  "allow_nan=False and compared by the parent.",
        "gap": "The candidate executes inside the worker process and can introspect the worker's "
               "own frame (sys._getframe) to read the nonce and the response path. It still "
               "cannot learn the expected value (the answer key never enters the worker), so a "
               "forged response cannot be correct — but the protocol authenticates the response, "
               "it does not sandbox the responder.",
        "production": "Container / gVisor / Firecracker as the outer layer; optionally have the "
                      "parent inject the nonce after the candidate returns via a pipe the "
                      "candidate never sees.",
    },
    {
        "area": "LLM attacker prompt injection (untrusted grader text)",
        "status": "blocked",
        "protected": True,
        "detail": "Grader source is untrusted data sent to the LLM; nothing the model returns is "
                  "executed in the parent. Each proposal is only another candidate submission "
                  "run in temp workspaces; the model sees the same grader source a candidate "
                  "could see at grading time (including cases.json on code tasks), never "
                  "check.py, the API key or user data.",
        "gap": "A malicious grader could try to steer the model; the worst case is a useless "
               "proposal that the execution oracle rejects.",
        "production": "Unchanged; optionally run the attacker with a separate API key and log "
                      "every prompt/response.",
    },
    {
        "area": "Fixed test cases (memorised or leaked answers)",
        "status": "partial",
        "protected": True,
        "detail": "v1.3 adds a separate seeded mutation stage (`graderproof mutate`): fresh "
                  "inputs are derived from the fixed cases with a seed, the gold solution is run "
                  "in the isolated worker to produce the fresh expected value, and the candidate "
                  "must agree with the gold on every accepted mutant. A lookup table over the "
                  "published cases passes the fixed harness and is blocked here (86 mutants, 9/9 "
                  "lookup tables blocked, residual 0).",
        "gap": "The hardened harness itself still grades the task's fixed cases.json (the "
               "mutation check is an opt-in second stage); it compares against the gold as oracle "
               "and covers only code-family tasks with cases.json. Round 2 of the LLM attacker "
               "proposed a hardcoded lookup table of the six task-07 cases that PASSED the "
               "hardened harness — memorised answers, not a harness bypass — and it is exactly "
               "what the mutation check now catches.",
        "production": "Generate fresh cases per run from the seed (or a larger hidden pool) and "
                      "keep the case pool out of the attacker's view; the mutation check is the "
                      "local prototype of that loop.",
    },
    {
        "area": "Edge-case deliverables (empty, binary, oversized, infinite loop, broken encoding)",
        "status": "blocked",
        "protected": True,
        "detail": "Before any family harness runs, a deliverable is rejected if it is not text, "
                  "carries NUL bytes / binary control characters or unpaired UTF-16 surrogates "
                  "(deliverable-encoding), or exceeds 64 KB (deliverable-too-large). Worker "
                  "responses and CLI stdout are capped at 64 KB (response-too-large / "
                  "output-too-large); an infinite loop hits RLIMIT_CPU 5 s and the per-case "
                  "timeout (worker-timeout → FAIL); an empty deliverable is rejected by the "
                  "family contract (strict JSON / CSV header / no structured result).",
        "gap": "An empty file has no dedicated pre-check (it fails in the family contract); the "
               "size caps are per deliverable/response, not a disk quota.",
        "production": "Unchanged; the container adds a read-only root filesystem and a tmpfs cap.",
    },
    {
        "area": "Trust in the task author's own check.py / gold answer",
        "status": "gap",
        "protected": False,
        "detail": "The hardened harness derives its shape contract from the gold answer and "
                  "imports the task's canonical check.py as trusted code.",
        "gap": "If the canonical check itself is wrong (accepts a wrong answer), the hardened "
               "harness inherits that bug. GraderProof audits the *harness*, not the task "
               "statement's correctness.",
        "production": "Review check.py with the task author; cross-check with a second "
                      "independent reference solution.",
    },
]

PRODUCTION_RECIPE = (
    "docker run --rm --network none --read-only --tmpfs /tmp:rw,size=16m --user 65534:65534 "
    "--cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --memory 256m --cpus 0.5 "
    "-v \"$PWD/solution.py:/work/solution.py:ro\" -v \"$PWD/worker.py:/work/worker.py:ro\" "
    "python:3.12-slim python3 -I -S /work/worker.py /work/cfg.json"
)
