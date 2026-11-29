"""Command-line interface for the Zod Coding Task Factory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import FactoryConfig
from .generator import TaskFactoryGenerator
from .repo_analyzer import RepoAnalyzer
from .validator import TaskValidator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zod-factory",
        description="Automated Harbor 0.25.x Coding Task Factory for colinhacks/zod",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Inspect a local colinhacks/zod clone")
    p_analyze.add_argument("--repo", type=Path, required=True, help="Path to local colinhacks/zod clone")
    p_analyze.add_argument("--allow-dirty", action="store_true", help="Skip clean working tree check")

    p_gen = sub.add_parser("generate", help="Generate 5 distinct Harbor 0.25.x task packages")
    p_gen.add_argument("--repo", type=Path, required=True, help="Path to local colinhacks/zod clone")
    p_gen.add_argument("--out", type=Path, default=Path("samples/tasks"), help="Output directory")
    p_gen.add_argument("--count", type=int, default=5, help="Number of tasks to generate")
    p_gen.add_argument("--offline", action="store_true", help="Use deterministic offline catalog instead of Gemini API")
    p_gen.add_argument("--allow-dirty", action="store_true", help="Skip clean working tree check")

    p_val = sub.add_parser("validate", help="Validate generated Harbor task packages")
    p_val.add_argument("--tasks-dir", type=Path, required=True, help="Directory containing task folders")
    p_val.add_argument("--harbor", action="store_true", help="Execute Harbor nop & oracle Docker runs")
    p_val.add_argument("--mutate", action="store_true", help="Run mutation testing against each task")
    p_val.add_argument("--report", type=Path, default=None, help="Optional path to write JSON report")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "analyze":
        snapshot = RepoAnalyzer(args.repo).analyze(verify_clean=not args.allow_dirty)
        print(
            json.dumps(
                {
                    "base_commit": snapshot.base_commit,
                    "is_clean": snapshot.is_clean,
                    "zod_version": snapshot.zod_version,
                    "source_files_count": len(snapshot.source_files),
                    "test_files_count": len(snapshot.test_files),
                },
                indent=2,
            )
        )
        return 0

    if args.command == "generate":
        cfg = FactoryConfig(repo_path=args.repo, output_dir=args.out, task_count=args.count)
        paths = TaskFactoryGenerator(cfg).run(offline=args.offline, verify_clean=not args.allow_dirty)
        for p in paths:
            print(f"Generated: {p}")
        return 0

    if args.command == "validate":
        validator = TaskValidator()
        task_dirs = sorted(p for p in args.tasks_dir.iterdir() if p.is_dir())
        outcomes = [
            validator.validate_task(t, run_harbor=args.harbor, run_mutation=args.mutate).dict()
            for t in task_dirs
        ]
        payload = json.dumps(outcomes, indent=2)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(payload + "\n", encoding="utf-8")
        print(payload)
        all_ok = all(o["structural_ok"] and (not args.harbor or o["matrix_passed"]) for o in outcomes)
        return 0 if all_ok else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
