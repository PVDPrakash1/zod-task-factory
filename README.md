# Zod Coding Task Factory (Innodata AI Hackathon — Track 1)

Automated **Harbor 0.25.x** feature-development task factory targeting **`colinhacks/zod`** (TypeScript / `vitest`), powered by **Google Gemini** (`GEMINI_API_KEY`).

## Project Structure

- `src/zod_task_factory/` — Core task factory package:
  - `config.py` — Environment & runtime configuration (`GEMINI_API_KEY`, `GEMINI_MODEL`, timeouts).
  - `gemini_client.py` — Zero-dependency Gemini REST API client with structured JSON output & retries.
  - `repo_analyzer.py` — Inspects a local `colinhacks/zod` clone (`git rev-parse HEAD`, clean-tree check, source/test inventory).
  - `variation.py` — 5-Axis Task Variation Strategy, Security Scope Filter, and Diversity Guard.
  - `generator.py` — Multi-stage task generation + `git apply --check` self-repair loop.
  - `harbor_emitter.py` — Emits Harbor 0.25.x task folders (`instruction.md`, `solution/`, `tests/`, `environment/Dockerfile`, `task.toml`).
  - `validator.py` — Structural validator, Harbor `nop`/`oracle` runner, and Mutation Testing engine.
  - `offline_catalog.py` — Deterministic 5-axis catalog for offline testing without spending API quota.
  - `cli.py` — CLI entry point (`zod-factory`).
- `samples/tasks/` — 5 generated Harbor 0.25.x task packages across 5 distinct variation axes.
- `scripts/` — `pin_base_commit.py` (stamp local `colinhacks/zod` SHA) and `run_validation_matrix.py` (run `nop`, `oracle`, and mutation tests).
- `tests/` — Python `unittest` suite (`python3 -m unittest discover -s tests -v`).
- `evidence/` — Validation reports (`validation_report.json`, `VALIDATION_SUMMARY.md`).
- `docs/` — `TECHNICAL_EXPLANATION.md` and `DEMO_WALKTHROUGH.md`.

## Prerequisites

- Python >= 3.11
- Git
- Docker (running) & Harbor CLI `0.25.x` (`pip install "harbor==0.25.*"`)
- Local clone of `colinhacks/zod` checked out at a clean, passing commit
- `export GEMINI_API_KEY="your-key-here"`

## Quick Start

```bash
# 1. Install package locally
pip install -e .

# 2. Analyze your local colinhacks/zod clone
zod-factory analyze --repo /path/to/zod

# 3. Generate 5 diverse Harbor 0.25.x feature-development tasks using Gemini
export GEMINI_API_KEY="your-key-here"
zod-factory generate --repo /path/to/zod --out ./generated_tasks --count 5

# 4. Run structural validation (or full Harbor Docker nop/oracle + mutation testing)
zod-factory validate --tasks-dir ./generated_tasks --report evidence/validation_report.json
zod-factory validate --tasks-dir ./generated_tasks --harbor --mutate --report evidence/harbor_matrix_results.json
```

## Validating the Included Sample Tasks

If you want to run the 5 included sample tasks in `samples/tasks/` against your local `colinhacks/zod` checkout:

```bash
python3 scripts/pin_base_commit.py /path/to/zod
python3 scripts/run_validation_matrix.py
```
