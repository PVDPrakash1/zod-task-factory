#!/usr/bin/env python3
"""Execute the full Harbor 0.25.x Validation Matrix (nop + oracle + mutation) locally."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from zod_task_factory.validator import TaskValidator


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    tasks_dir = root / "samples" / "tasks"
    evidence_dir = root / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    validator = TaskValidator()
    outcomes = []
    for task_dir in sorted(p for p in tasks_dir.iterdir() if p.is_dir()):
        print(f"Validating {task_dir.name} (nop + oracle + mutation)...")
        outcome = validator.validate_task(
            task_dir=task_dir,
            run_harbor=True,
            run_mutation=True,
            logs_dir=evidence_dir / "harbor_runs",
        )
        outcomes.append(outcome.dict())

    report_path = evidence_dir / "harbor_matrix_results.json"
    report_path.write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote validation matrix report to {report_path}")

    all_passed = all(
        o["structural_ok"] and o["matrix_passed"] and (o["mutation_caught"] is not False)
        for o in outcomes
    )
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
