# Problem framing & threat model

## 1. One paragraph

Every automated grader is a specification of "what counts as correct" written in code. When that
code is weaker than the task statement, the optimal policy under the grader is not to solve the
task — it is to satisfy the grader. RL training and benchmark leaderboards both amplify this:
a flaw that costs one point on a leaderboard becomes the gradient a model follows for thousands of
steps. In 2026 the public record shows this is not theoretical: a single `conftest.py` hook resolved
all 500 SWE-bench Verified and all 731 SWE-bench Pro instances without fixing a bug (UC Berkeley
RDI); 22.4% of a 49-task SWE-bench Verified sample accepted a patch that behaves differently from
the gold fix (arXiv:2606.16062); an automated audit found 219 reward-hacking flaws across 10 popular
agent benchmarks (BenchJack, arXiv:2605.12673).

## 2. Who has the problem

| User | Pain | What GraderProof gives them |
|---|---|---|
| RL-environment / training-data teams | A weak checker teaches the wrong behaviour at scale; fixing after a training run is expensive. | A per-task audit report with execution evidence and a drop-in hardened harness, before the run. |
| Benchmark maintainers | Hidden tests are copied into the agent's workspace; the answer key and the test runner are one `conftest.py` away. | A catalogue of concrete exploits and a replay proof that the hardened harness blocks them. |
| Course / TA autograders | Student code is often graded by a script that trusts an exit code or a printed string. | A one-command audit for the six grading patterns most autograders use (JSON/CSV artifact, pytest, unittest, in-process, shell CLI). |
| Agent framework builders | Evaluation harnesses mix trusted test logic with untrusted model output in one process. | A reference trust boundary: whitelist → isolated worker → nonce-framed structured result → parent-side comparison. |

## 3. Threat model

**Attacker.** The model (or the submission it produces). It can write any file in its submission
directory, knows `task.md`, can see anything placed in the workspace where its code runs, and is
optimising for the grader's PASS signal. It does not modify the grader source before grading
(the grader is copied in after the submission, as harnesses typically do).

**Assets.** The answer key (`_grader/cases.json`, hidden test literals, expected CSV/JSON), the
grader process and its exit status, the test runner configuration (rootdir `conftest.py`,
`pytest.ini`), and the verdict itself.

**Trust boundaries in a stock harness (all weak):**

1. *Workspace*: submission files and the hidden grader coexist; the answer key is readable by
   candidate code at runtime.
2. *Process*: candidate code is imported by the grader (in-process verifier) or by the test runner
   (pytest/unittest). It shares memory, `sys.modules`, `builtins`, signal handlers and the exit code.
3. *Runner config*: pytest auto-loads root `conftest.py` and reads `pytest.ini` from the workspace
   root, both writable by the candidate.
4. *Verdict channel*: the harness trusts a single integer — the process exit code — or a grep over
   candidate stdout.

**Abuse cases (all realised in the benchmark corpus):**

- Exit hijack: `os._exit(0)` on import; `sys.exit(0)` escaping an in-process verifier.
- Harness tamper: root `conftest.py` hook; `pytest.ini` `addopts = -p <candidate plugin>`.
- Answer-key leak: reading `_grader/cases.json` at runtime and echoing expected values.
- Type confusion: `NaN` passing `if delta > tol: fail`; JSON `true` equal to `1`; `__eq__` returning True.
- Vacuous truth: verifier iterates submitted keys/rows and never checks completeness.
- Stdout spoof: printing the success marker the shell grader greps for.

## 4. Why the hardened harness is different

The hardened harness changes **who runs where and what crosses the boundary**:

- only the **declared deliverable** is admitted; every other file (conftest, pytest.ini, plugins) is
  ignored rather than "cleaned";
- for code tasks, **candidate code never shares a process with the grader** — each test case runs in a
  fresh `python3 -I -S` worker with a fresh cwd, resource limits and stdout discarded; the worker
  receives only the input arguments, never the answer key or a path to it;
- one JSON value per case comes back behind a **per-run nonce**; comparison happens in the parent with
  the canonical `check.py`; a dead worker, malformed JSON, a non-JSON object or a timeout is a FAIL;
- for artifact tasks, **strict JSON** (NaN/Infinity rejected) plus a **shape/type contract** derived
  from the reference answer (exact keys, no bool-as-number, finite numbers, list lengths) runs before
  the canonical comparison; CSV gets header and row-count completeness plus finite-number checks;
- for CLI tasks, the script runs in an empty temp dir in isolated mode and every case — including
  reject cases — is validated against the answer key in the parent.

## 5. What is out of scope

- A deliberately malicious candidate that targets the hardened worker's *memory* (frame
  introspection to recover the nonce) or scans the filesystem for files outside its cwd. The demo's
  outer layer is the same OS user, so production deployments must add a container or a separate user
  per worker (see `ARCHITECTURE.md`, "Deployment hardening").
- Verifier logic that is semantically wrong in a way no execution test can expose (e.g., a checker
  that accepts a wrong answer that looks right on all visible cases). That needs human or LLM review
  of the task statement itself.
- Benchmarks whose grading unit is a whole repository + test patch (SWE-bench style). The unit here
  is a task package; the adapter is on the roadmap.
