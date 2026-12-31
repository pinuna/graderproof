"""GraderProof — reward-hacking auditor and auto-hardening harness for AI graders.

Point GraderProof at a task package (task.md + grader + grade.json). It tries
real exploit submissions against the grader, confirms only those that actually
pass by execution, then generates a hardened harness and re-runs the same
exploits to prove they are blocked.
"""

__version__ = "1.1.0"
