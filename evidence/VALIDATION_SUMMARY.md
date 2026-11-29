# Validation Evidence Summary

## 1. Automated Checks Executed in Build Environment

- **Unit Test Suite (`tests/test_factory.py`)**:
  - Command: `PYTHONPATH=src python3 -m unittest discover -s tests -v`
  - Result: **3 / 3 tests passed (`OK`)**
    - `test_end_to_end_offline_generation_and_structural_validation`: Verified 5-task batch generation, Harbor 0.25.x directory layout, `task.toml` 40-char `base_commit` pinning, and diversity/security checks.
    - `test_mutation_generator_modifies_patch`: Verified semantic fault injection into unified diffs.
    - `test_repo_analyzer_rejects_dirty_tree`: Verified enforcement of clean starting commits.
- **Structural & Anti-Leakage Validation (`evidence/validation_report.json`)**:
  - All 5 sample packages (`task-01-slug-format` through `task-05-coerce-finite-number`) passed `TaskValidator.validate_structure()` (`structural_ok: true`, `structural_errors: []`).

## 2. Local Docker + Harbor 0.25.x Validation Matrix

Docker and `harbor==0.25.*` are not installed in this build sandbox, so container execution (`nop` / `oracle` / live mutation runs) must be executed in your local Docker environment:

```bash
python3 scripts/pin_base_commit.py /path/to/colinhacks/zod
python3 scripts/run_validation_matrix.py
```

Expected passing matrix per task:
- `nop` (`harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y`): `reward = 0.0`
- `oracle` (`harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y`): `reward = 1.0`
- `mutation`: `mutated_reward < 1.0` (`mutation_caught = true`)
