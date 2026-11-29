# End-to-End Walkthrough Demo Script

Use this checklist and command sequence when recording the Track 1 walkthrough video.

## 1. Environment Check (0:00 – 0:30)
Show Docker running, Harbor 0.25.x installed, and `GEMINI_API_KEY` exported:
```bash
docker info --format '{{.ServerVersion}}'
harbor --version
python3 --version
echo "GEMINI_API_KEY set: $([ -n "$GEMINI_API_KEY" ] && echo yes || echo no)"
```

## 2. Repository Analysis (0:30 – 1:15)
Inspect the clean `colinhacks/zod` checkout:
```bash
zod-factory analyze --repo /path/to/zod
```
Point out the 40-character `base_commit`, `is_clean: true`, and discovered `vitest` test suites.

## 3. Automated Task Generation (1:15 – 2:30)
Run the pipeline to generate 5 distinct Harbor task packages across the 5 variation axes:
```bash
zod-factory generate --repo /path/to/zod --out ./demo_tasks --count 5
ls -la demo_tasks/
```
Briefly open one generated `instruction.md` and `task.toml` to show zero test leakage and the recorded `base_commit`.

## 4. Harbor Validation Matrix (`nop` & `oracle`) + Mutation Testing (2:30 – 4:00)
Run the automated validation matrix and mutation test:
```bash
harbor run -p ./demo_tasks/task-01-slug-format -a nop -k 1 -o ./demo_out/nop --no-delete -y
harbor run -p ./demo_tasks/task-01-slug-format -a oracle -k 1 -o ./demo_out/oracle --no-delete -y
zod-factory validate --tasks-dir ./demo_tasks --harbor --mutate --report evidence/harbor_matrix_results.json
```
Highlight:
- `nop` reward = `0.0` (new feature tests fail, regression tests pass).
- `oracle` reward = `1.0` (all feature and regression tests pass).
- Mutation test catches deliberate fault (`reward < 1.0`).
