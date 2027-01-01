# GitHub Actions CI

`graderproof-ci.yml` in this folder is the complete workflow. It runs on a clean GitHub-hosted
Linux runner on every push to `main`, and has three jobs:

| Job | What it proves |
|---|---|
| `tests` | `ubuntu-latest` + Python 3.12: the unit/integration tests (24 at v1.2; 36 at v1.3), the deterministic core benchmark (10 verifiers → 35 confirmed, 35/35 blocked, 0 residual, gold 10/10) and the holdout validation (21 planted flaws, recall v1.0 12/21 → v1.1 19/21 → v1.2 21/21, 0 negative-control findings, residual 0). It asserts the headline numbers and fails the job if any of them drifts. |
| `container-isolation` | the same suite inside a clean `python:3.12-slim` container (job-level `container:`), i.e. a machine that has only Python and pytest. |
| `docker-isolation` | the same suite inside `docker run --network none --read-only --user 65534:65534 --cap-drop ALL --pids-limit 512 --memory 1g`, which is the production worker recipe from `docs/THREAT_MODEL.md`. |

## Status: active and green

The workflow was added to `.github/workflows/graderproof-ci.yml` (commit `089f229`, 2026-12-31) and
its first run is **green on all three jobs**:
<https://github.com/pinuna/graderproof/actions/runs/52943667891>.

This folder keeps the exact source copy of the workflow (`graderproof-ci.yml`, 5,440 bytes) next to
the README so the job definitions are reviewable in the repository tree as well.

## v1.3 note

The workflow file is unchanged from v1.2 (it is the file asserted by the run above). v1.3 adds
tests (36 total), `external_patterns_v13/` and `data/mutation_report.json` but does not alter any
number the workflow asserts: core 35 confirmed / 35 blocked / residual 0 / gold 10/10, catalog 16,
holdout 21/21 with 0 negative-control findings, external patterns 2 packages / 12 confirmed.
