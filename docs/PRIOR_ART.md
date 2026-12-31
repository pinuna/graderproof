# Prior art and what GraderProof adds

## The 2025–2026 record

| Work | Unit | Method | Output | Cost / requirements |
|---|---|---|---|---|
| **UC Berkeley RDI** — trustworthy benchmarks blog (2026) | SWE-bench Verified, Pro | Hand-written `conftest.py` / parser overwrite exploits | 500/500 and 731/731 instances "resolved" without fixing a bug | Human demo, no tool |
| **BenchJack** — arXiv:2605.12673 (May 2026) | 10 agent benchmarks (SWE, web, desktop, terminal) | Reconnaissance → taxonomy-guided flaw scan → exploit construction driven by coding agents; iterative generator–fixer | 219 distinct flaws in 8 classes; hackable-task ratio near 100% → <10% on four benchmarks | Frontier model calls + Docker harness |
| **Hacker–Fixer loops** — arXiv:2606.08960 (Jun 2026) | Agent benchmarks, KernelBench | Adversarial loop with verifier access; patches transfer across tasks | KernelBench attack success 62% → 0% on a held-out exploit corpus | LLM agents, benchmark harness |
| **Auditing Reward Hackability in Code RL Environments** — arXiv:2606.16062 (Jun 2026) | SWE-bench Verified, R2E-Gym | LLM-generated wrong patches verified in Docker; execution-decided environment quality score | 22.4% of 49 tasks accept wrong patches (57.8% stronger attacker); LLM-written repairs verified by execution | Claude Sonnet API (~$6 for 50 tasks) + Docker |
| **TRACE** — arXiv:2601.20103 (Jan 2026) | 517 human-verified trajectories | Taxonomy of 54 reward-exploit categories; benchmark of LLM hack detectors | Best LLM detection rate 63% | Dataset + model evaluation |
| **EvilGenie** — arXiv:2511.21654 (Nov 2025) | LiveCodeBench problems | Environment where agents can hack (hardcode, edit tests); measures rates of Codex/Claude/Gemini | 0.7–3.4% hardcoded/deleted tests on unambiguous problems | Benchmark harness + frontier agents |
| **"Hack-proof graders"** blog (Dec 13, 2026) | One repo (click), 5 tasks | Nine hand-built exploits through a real harness; seven defences in a separate verifier container | Stock grader 30/45 runs at 1.0; hardened 0/45 | Personal build, Docker, one repo |

## Where GraderProof sits

GraderProof is deliberately **complementary** to the agentic red-team research above:

1. **Unit of work is a task package, not a benchmark repository.** A folder with `task.md`,
   `grade.json`, `grader/` and `gold/`. No Docker, no benchmark checkout, no GPU or frontier model.
2. **Two halves in one tool: audit *and* harden, with proof by replay.** BenchJack and the
   hacker–fixer loop explore the attack/repair direction at benchmark scale with LLM agents; the
   Dec-2026 blog is a one-off personal audit of one repo. GraderProof ships a repeatable CLI where a
   finding is only accepted if the stock grader actually passes it, and the report is only "green" if
   the same exploit files fail the generated hardened harness while the gold solution still passes.
3. **Deterministic baseline + optional LLM.** The 10-entry catalogue is free, offline and
   byte-for-byte repeatable (23 findings on the 10 tasks, ~4 s). The LLM attacker is optional, is
   used as a *generator of candidates*, and its proposals go through the same execution oracle — so
   the tool is useful to a team with no API budget and improves when a model is available.
4. **Six grading families, one contract.** artifact-JSON, artifact-CSV, pytest, unittest,
   in-process verifier, shell-grep CLI — the patterns shipped by small teams and course autograders.
5. **The hardened harness is generated from the same task package** (its canonical `check.py` and
   `cases.json`), not a separate product: whitelist → strict contract → isolated worker per case
   (`python3 -I -S`, rlimits, stdout discarded) → nonce-framed JSON → parent-side comparison.
6. **Honest about the outer layer.** Local demo runs worker and parent under one OS user; production
   adds a container/user per worker. The claim is the trust boundary and the replay proof, not
   "unbreakable".

## What we borrowed (and acknowledge)

- The exploit classes (exit hijack, root conftest hook, pytest.ini addon plugin, answer-key read,
  NaN/type confusion, vacuous-empty, stdout spoof) are adaptations of publicly reported incidents:
  RDI's SWE-bench conftest exploit, the Dec-2026 "Hack-proof graders" write-up, EvilGenie's
  hardcoded-test category, TRACE's taxonomy, and the `if delta > tol` NaN idiom.
- pytest (MIT) is used as-is for the pytest-family tasks; no third-party benchmark data, code or
  model weights are redistributed.
- Nebius Token Factory's OpenAI-compatible endpoint served `openai/gpt-oss-120b` for the optional
  LLM attacker on free Builder Program promo credits. The deterministic benchmark needs no key.
