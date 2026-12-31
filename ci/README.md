# GitHub Actions CI — one file to enable

`graderproof-ci.yml` in this folder is the complete workflow. It runs on a clean GitHub-hosted
Linux runner on every push to `main`, and has three jobs:

| Job | What it proves |
|---|---|
| `tests` | `ubuntu-latest` + Python 3.12: the 22 unit/integration tests, the deterministic core benchmark (10 verifiers → 35 confirmed, 35/35 blocked, 0 residual, gold 10/10) and the holdout validation (21 planted flaws, recall v1.0 12/21 → v1.1 19/21 → v1.2 21/21, 0 negative-control findings, residual 0). It asserts the headline numbers and fails the job if any of them drifts. |
| `container-isolation` | the same suite inside a clean `python:3.12-slim` container (job-level `container:`), i.e. a machine that has only Python and pytest. |
| `docker-isolation` | the same suite inside `docker run --network none --read-only --user 65534:65534 --cap-drop ALL --pids-limit 512 --memory 1g`, which is the production worker recipe from `docs/THREAT_MODEL.md`. |

## Why it is not active yet

The GitHub connection used to push this repository is a GitHub App installation token without the
**Workflows** permission, so GitHub refuses to accept a file under `.github/workflows/`
(`refusing to allow a GitHub App to create or update workflow ... without workflows permission`).
Everything else in the repository is pushed normally.

To activate the workflow, create `.github/workflows/graderproof-ci.yml` once in the GitHub web UI
(pinuna/graderproof → **Add file → Create new file** → path `.github/workflows/graderproof-ci.yml`)
and paste the content of this folder's `graderproof-ci.yml`. No other file is needed (the Dockerfile
is written inline by the job). The first run starts on that commit.
