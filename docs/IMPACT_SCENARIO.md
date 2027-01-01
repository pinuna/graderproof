# Impact scenario — what a weak verifier costs an industrial-data RL task builder

**Primary persona (1st of 4):** a small team that turns industrial documents — engineering drawings,
inspection notes, bills of materials, sensor logs — into reinforcement-learning tasks with a
**verification rule** (the work of a General Data Company–type team, and the first thing three of
this hackathon's four judges do every day). The rule is the product; the model is trained to satisfy it.

This page puts a **cost number** on the failure mode GraderProof exists for. Every external figure is
cited; every internal figure is a labelled assumption, and the arithmetic is shown so a reviewer can
replace our numbers with theirs.

## 1. The failure mode in one line

A verifier that can be satisfied without doing the task does not fail loudly — it **trains the policy
to cheat** (the gradient follows the cheapest PASS), and the team only finds out after paying for the
run, the expert re-review, and a re-run.

## 2. Published evidence that this happens (external, cited)

| Source | Measurement |
|---|---|
| UC Berkeley RDI (2026) — `rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/` | one root `conftest.py` hook resolved **500/500** SWE-bench Verified and **731/731** Pro instances with no bug fixed |
| arXiv:2606.16062 (Jun 2026) | **22.4%** of 49 SWE-bench Verified tasks accepted a Docker-verified patch that behaves differently from the gold fix; **57.8%** against a stronger attacker |
| BenchJack, arXiv:2605.12673 (May 2026) | **219** distinct reward-hacking flaws across 10 popular agent benchmarks; hackable-task ratio near 100% → under 10% on four |
| TRACE, arXiv:2601.20103 (Jan 2026) | **54** exploit categories, 517 human-verified trajectories; best LLM detector reaches **63%** |
| EvilGenie, arXiv:2511.21654 | frontier coding agents hardcode test cases and edit or delete test files in unambiguous settings |

## 3. Cost model (assumptions labelled — arithmetic shown)

**Assumptions for a mid-size industrial-document RL suite**

| # | Assumption | Value | Basis |
|---|---|---:|---|
| A1 | Tasks in the verifier suite | 200 | a typical mid-size environment build (assumption) |
| A2 | Share of verifiers a non-solution can pass | 5% / 22.4% / 57.8% | low = optimistic floor / **base and high = arXiv:2606.16062** (49-task sample; stronger attacker) |
| A3 | One training run | 8 GPUs × 72 h = 576 GPU-hours | assumption |
| A4 | GPU price | $2.50 / GPU-hour | assumption for H100-class cloud capacity |
| A5 | Expert re-review | 20 min per task × $60/h loaded cost | assumption for an engineer who owns the verification rule |
| A6 | Re-run after fixing the verifier | 1 extra training run | assumption |

**Resulting cost of one escape (low / base / high)**

| Line item | Low | **Base** | High |
|---|---:|---:|---:|
| Tasks that can be rewarded without solving | 10 of 200 | **45 of 200** | 116 of 200 |
| Wasted GPU compute (run + re-run, A3·A4·A6) | $1,440 | **$2,880** | $4,320 |
| Expert re-review of the suite (A5: 200 × 20 min) | $2,000 | **$4,000** | $8,000 |
| Extra engineer week (high only) | — | — | $2,400 |
| **Total per escape** | **~$3,440** | **~$6,880** | **~$14,720** |

The base figure is deliberately conservative: it prices **one** escape and assumes the team notices
at the next evaluation. Silent reward hacking that survives several runs multiplies the compute line
by the number of wasted runs.

## 4. What GraderProof costs against that (measured, this repository)

| Quantity | Measured value | Source |
|---|---:|---|
| Tier-1 deterministic audit (16-entry catalogue, execution oracle, 3-layer ablation) | **$0** — local CPU, no API key | `data/audit_report.json` |
| Per-task latency in a real 1,000-task batch | mean **809.5 ms** · p50 **199.1 ms** · p95 **3,123 ms** | `data/benchmark_1000.json` |
| 200-task suite, Tier-1 | **< 3 minutes of CPU** (200 × 0.81 s ≈ 162 s) | derived from the batch mean |
| Share of the 1,000-task batch resolved at the $0 tier (no LLM spend) | **90.0%** (900/1,000) | `data/benchmark_1000.json` |
| LLM escalation (10% of the batch) at an assumed open-weight list price | **$0.31** for 1,000 tasks (vs $3.06 with no pre-filter) | `docs/BENCHMARK_1000.md` |
| Fresh-case mutation check on 9 code tasks (86 seeded mutants) | **5.3 s**, $0 | `docs/MUTATION_REPORT.md` |
| Break-even | **one avoided base-case escape (~$6,880) is ≈ 9,300× the measured LLM cost of auditing 1,000 tasks at the assumed list price** | derived |

So the comparison is not "cheap vs expensive tooling". It is **$0 and seconds before the run versus
thousands of dollars and days after the run** — for the exact team whose verification rules are the
product.

## 5. What is still assumption, and what we have not measured

- A1, A3–A6 are assumptions, not measurements from a customer; only A2 is an external measurement and
  it comes from a 49-task public sample, not from an industrial-document suite.
- We have **no external users** yet; the cost of an escape for a General Data Company–type team is
  our model, not an observed invoice.
- The 90% pre-filter share is measured on our 20 committed packages cycled 50× — it says the tier-1
  audit resolves catalogue-class flaws without LLM spend, not that 90% of any real suite is hackable.
- The escape cost does not include reputational or contractual damage (e.g. a customer discovering a
  reward-hacked policy in production).
