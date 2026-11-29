"""Unit tests for the Zod Coding Task Factory pipeline."""

from __future__ import annotations

import json
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

from zod_task_factory.config import FactoryConfig
from zod_task_factory.generator import TaskFactoryGenerator
from zod_task_factory.repo_analyzer import RepoAnalyzer
from zod_task_factory.validator import TaskValidator
from zod_task_factory.variation import check_batch_diversity


class TestZodTaskFactory(unittest.TestCase):
    def _init_mock_zod_repo(self, root: Path) -> str:
        subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "ci@example.com"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "CI"], cwd=root, check=True)

        pkg_dir = root / "packages" / "zod"
        src_dir = pkg_dir / "src" / "v4" / "classic"
        test_dir = src_dir / "tests"
        test_dir.mkdir(parents=True)

        (pkg_dir / "package.json").write_text(
            json.dumps({"name": "zod", "version": "4.6.7"}), encoding="utf-8"
        )
        (src_dir / "schemas.ts").write_text("export const version = 4;\n", encoding="utf-8")
        (src_dir / "errors.ts").write_text("export class ZodError {}\n", encoding="utf-8")
        (test_dir / "string.test.ts").write_text("// baseline test\n", encoding="utf-8")

        subprocess.run(["git", "add", "."], cwd=root, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()
        return sha

    def test_end_to_end_offline_generation_and_structural_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo_dir = tmp_path / "zod"
            repo_dir.mkdir()
            sha = self._init_mock_zod_repo(repo_dir)

            out_dir = tmp_path / "tasks"
            cfg = FactoryConfig(repo_path=repo_dir, output_dir=out_dir, task_count=5)
            generated = TaskFactoryGenerator(cfg).run(offline=True)
            self.assertEqual(len(generated), 5)

            validator = TaskValidator()
            for task_dir in generated:
                ok, errors = validator.validate_structure(task_dir)
                self.assertTrue(ok, f"{task_dir.name} failed structural check: {errors}")
                meta = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))["metadata"]
                self.assertEqual(meta["base_commit"], sha)
                self.assertEqual(meta["repository"], "colinhacks/zod")

    def test_mutation_generator_modifies_patch(self) -> None:
        validator = TaskValidator()
        sample_patch = (
            "diff --git a/a.ts b/a.ts\n"
            "--- a/a.ts\n"
            "+++ b/a.ts\n"
            "@@ -1 +1,3 @@\n"
            "+export function ok(x: number): boolean {\n"
            "+  return x === 1;\n"
            "+}\n"
        )
        mutated, desc = validator.create_mutated_patch(sample_patch)
        self.assertNotEqual(mutated, sample_patch)
        self.assertIn("!==", mutated)
        self.assertIn("===", desc)

    def test_repo_analyzer_rejects_dirty_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp) / "zod"
            repo_dir.mkdir()
            self._init_mock_zod_repo(repo_dir)
            (repo_dir / "dirty.txt").write_text("uncommitted", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                RepoAnalyzer(repo_dir).analyze(verify_clean=True)


if __name__ == "__main__":
    unittest.main()
