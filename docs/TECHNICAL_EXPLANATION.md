# Technical Explanation — Zod Coding Task Factory

## 1. Architecture Overview

The **Zod Coding Task Factory** (`zod-task-factory`) is an automated pipeline that ingests a clean local checkout of [`colinhacks/zod`](https://github.com/colinhacks/zod) and synthesizes 5 substantively distinct **Harbor 0.25.x** feature-development task packages.

```
Local colinhacks/zod Clone
   │
   ▼  (1) RepoAnalyzer: git rev-parse HEAD, clean-tree gate, TS & vitest inventory
RepoSnapshot
   │
   ▼  (2) Variation Engine + GeminiClient: 5-Axis allocation + prior-symbol exclusion
FeatureTaskSpec (x5)
   │
   ├─► Security & Scope Filter (blocks network calls, dynamic exec, secrets, bugfix framing)
   ├─► Git Patch Pre-Check & Self-Repair Loop (git apply --check)
   └─► Batch Diversity Guard (unique axes, zero symbol overlap, Jaccard <= 0.60)
   │
   ▼  (3) HarborEmitter: writes instruction.md, solution/, tests/, environment/, task.toml
Harbor 0.25.x Task Packages (x5)
   │
   ▼  (4) TaskValidator: Structural checks + Harbor nop (0.0) & oracle (1.0) + Mutation Testing
Validation & Mutation Evidence
```

## 2. Design Decisions & Core Assumptions

- **Target Repository (`colinhacks/zod`)**: Selected for its clean TypeScript architecture (`packages/zod/src/v4/`), fast `vitest` test runner, and well-defined domain boundaries (primitive formats, object combinators, parsing pipelines, `ZodError` formatting, and coercion).
- **Zero-Dependency Gemini Client**: `GeminiClient` uses Python's standard library (`urllib.request`) to call the Gemini `generateContent` REST API with `responseMimeType: "application/json"` and exponential backoff retries. This avoids fragile SDK version conflicts in containerized judge environments.
- **Strict Clean-Commit & Anti-Leakage Guarantees**:
  - `RepoAnalyzer` enforces `git status --porcelain == ""` and records the exact 40-character SHA in `task.toml` (`base_commit`) and `environment/Dockerfile`.
  - `instruction.md` is audited to ensure it never references `fail_to_pass.json`, `pass_to_pass.json`, or the feature test filename.
- **SWE-bench-Style Verifier (`tests/test.sh`)**:
  - Runs all regression suites listed in `pass_to_pass.json` first; if any regression test fails, reward is immediately `0.0`.
  - Runs the new feature test suite with `vitest --reporter=json` and computes `hits / len(fail_to_pass)` to produce an exact `[0.0, 1.0]` reward in `/logs/verifier/reward.txt`.

## 3. Task Variation Strategy (5-Axis Matrix)

To guarantee substantive behavioral diversity rather than superficial rewording, each batch of 5 tasks is deterministically partitioned across five orthogonal axes (`src/zod_task_factory/variation.py`):

1. **`schema_primitive_or_format`**: New primitive format validators (e.g., `z.string().slug()`).
2. **`combinator_or_composition`**: Object/union structural combinators (e.g., `z.object().requireAtLeastOne()`).
3. **`refinement_or_transform_pipeline`**: Sync/async parsing lifecycle hooks (e.g., `ZodType.tap()`).
4. **`error_formatting_or_introspection`**: `ZodError` projections and path formatting (e.g., `ZodError.flattenByPath()`).
5. **`coercion_or_serialization`**: Strict coercion and codec rules (e.g., `z.coerce.finiteNumber()`).

In addition, `check_batch_diversity()` enforces:
- Zero shared `exported_symbols` across tasks in a batch.
- Pairwise Jaccard token similarity on `behavioral_rules` <= `0.60`.

## 4. Mutation Testing Strategy

`TaskValidator.create_mutated_patch()` injects targeted semantic faults into `solution/patch.diff` (such as inverting `===` to `!==`, flipping boolean returns `true`/`false`, corrupting regex checks, or dropping `ZodIssue` emissions) and re-runs Harbor's `oracle` pass. A valid test suite must catch the mutation by dropping the reward below `1.0`.

## 5. Declared Models & Tools

- **Primary LLM**: Google Gemini (`gemini-2.5-pro` default, configurable via `GEMINI_MODEL`, authenticated via `GEMINI_API_KEY`).
- **Evaluation Framework**: Harbor CLI `0.25.x` (`harbor==0.25.*`) with Docker.
- **Target Build & Test Stack**: Node.js 22, `pnpm`, TypeScript, `vitest`.
- **Reused Components**: Python 3.11+ standard library (`urllib`, `subprocess`, `tomllib`, `unittest`), `pydantic` for schema validation.
