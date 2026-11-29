"""Harbor 0.25.x Validation Matrix runner and Mutation Testing engine."""

from __future__ import annotations

import json
import stat
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

from .models import ValidationOutcome


REQUIRED_FILES = (
    "instruction.md",
    "task.toml",
    "solution/solve.sh",
    "solution/patch.diff",
    "tests/test.sh",
    "tests/fail_to_pass.json",
    "tests/pass_to_pass.json",
    "environment/Dockerfile",
)


class TaskValidator:
    """Validates Harbor task packages structurally, via Harbor CLI, and via mutation testing."""

    def validate_structure(self, task_dir: Path) -> tuple[bool, list[str]]:
        """Verify all Harbor 0.25.x files, metadata, permissions, and anti-leakage rules."""
        errors: list[str] = []
        for rel in REQUIRED_FILES:
            p = task_dir / rel
            if not p.exists():
                errors.append(f"Missing required file: {rel}")

        if errors:
            return False, errors

        # Executable checks
        for exe_rel in ("solution/solve.sh", "tests/test.sh"):
            p = task_dir / exe_rel
            if not (p.stat().st_mode & stat.S_IXUSR):
                errors.append(f"Script is not executable: {exe_rel}")

        # task.toml checks
        try:
            toml_data = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))
            meta = toml_data.get("metadata", {})
            if meta.get("repository") != "colinhacks/zod":
                errors.append(f"Expected metadata.repository='colinhacks/zod', got {meta.get('repository')!r}")
            commit = str(meta.get("base_commit", ""))
            if not re.fullmatch(r"[0-9a-f]{40}", commit):
                errors.append(f"metadata.base_commit must be a 40-char lowercase hex SHA, got {commit!r}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Invalid task.toml: {exc}")

        # fail_to_pass / pass_to_pass JSON checks
        for jf in ("tests/fail_to_pass.json", "tests/pass_to_pass.json"):
            try:
                arr = json.loads((task_dir / jf).read_text(encoding="utf-8"))
                if not isinstance(arr, list) or len(arr) == 0:
                    errors.append(f"{jf} must be a non-empty JSON list")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Invalid JSON in {jf}: {exc}")

        # Anti-leakage check in instruction.md
        instr = (task_dir / "instruction.md").read_text(encoding="utf-8")
        if len(instr.strip()) < 80:
            errors.append("instruction.md is too short to specify a complete feature")
        if "fail_to_pass" in instr or "pass_to_pass" in instr:
            errors.append("instruction.md leaks verifier metadata filenames")

        # Ensure at least one .test.ts file exists in tests/
        if not list((task_dir / "tests").glob("*.test.ts")):
            errors.append("tests/ must contain at least one *.test.ts Vitest suite")

        return len(errors) == 0, errors

    def run_harbor_pass(self, task_dir: Path, agent: str, out_dir: Path) -> float | None:
        """Execute `harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y`."""
        if shutil.which("harbor") is None:
            raise EnvironmentError("harbor CLI (0.25.x) not found on PATH")

        out_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            "harbor",
            "run",
            "-p",
            str(task_dir),
            "-a",
            agent,
            "-k",
            "1",
            "-o",
            str(out_dir),
            "--no-delete",
            "-y",
        ]
        subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=900)

        # Locate reward.txt or result.json produced by Harbor
        for reward_file in out_dir.rglob("reward.txt"):
            raw = reward_file.read_text(encoding="utf-8").strip()
            try:
                return float(raw)
            except ValueError:
                return None
        return None

    @staticmethod
    def create_mutated_patch(patch_diff: str) -> tuple[str, str]:
        """Introduce a deliberate semantic fault into a unified diff for mutation testing."""
        replacements = [
            (r"\breturn true\b", "return false", "inverted boolean return true -> false"),
            (r"\breturn false\b", "return true", "inverted boolean return false -> true"),
            (r"===", "!==", "inverted strict equality === -> !=="),
            (r"!==", "===", "inverted strict inequality !== -> ==="),
            (r"\.test\(", ".test(String() + ", "corrupted regex test input"),
            (r"\bissues\.push\(", "void (", "suppressed ZodIssue emission"),
            (r"\breturn value;", "return undefined as any;", "corrupted tap return value"),
        ]
        lines = patch_diff.splitlines()
        for idx, line in enumerate(lines):
            if line.startswith("+") and not line.startswith("+++"):
                for pattern, repl, desc in replacements:
                    if re.search(pattern, line):
                        lines[idx] = re.sub(pattern, repl, line, count=1)
                        return "\n".join(lines) + "\n", desc
        return patch_diff, "no_mutable_operator_found"

    def run_mutation_test(self, task_dir: Path, out_dir: Path) -> tuple[bool | None, str]:
        """Clone task into a temp dir with mutated patch and verify oracle reward drops < 1.0."""
        patch_file = task_dir / "solution" / "patch.diff"
        orig_patch = patch_file.read_text(encoding="utf-8")
        mutated_patch, mutation_desc = self.create_mutated_patch(orig_patch)
        if mutation_desc == "no_mutable_operator_found":
            return None, mutation_desc

        if shutil.which("harbor") is None:
            return None, f"mutation_prepared ({mutation_desc}); harbor CLI unavailable for container run"

        with tempfile.TemporaryDirectory(prefix="zod_mutate_") as tmp:
            mut_task = Path(tmp) / task_dir.name
            shutil.copytree(task_dir, mut_task)
            (mut_task / "solution" / "patch.diff").write_text(mutated_patch, encoding="utf-8")
            reward = self.run_harbor_pass(mut_task, "oracle", out_dir / "mutation")
            caught = reward is not None and reward < 1.0
            return caught, f"{mutation_desc} -> mutated_reward={reward}"

    def validate_task(
        self,
        task_dir: Path,
        run_harbor: bool = False,
        run_mutation: bool = False,
        logs_dir: Path | None = None,
    ) -> ValidationOutcome:
        """Run structural checks and optional Harbor nop/oracle + mutation passes."""
        struct_ok, struct_errors = self.validate_structure(task_dir)
        outcome = ValidationOutcome(
            task_id=task_dir.name,
            structural_ok=struct_ok,
            structural_errors=struct_errors,
        )
        if not struct_ok or not run_harbor:
            return outcome

        work_logs = (logs_dir or Path("evidence/harbor_runs")) / task_dir.name
        nop_r = self.run_harbor_pass(task_dir, "nop", work_logs / "nop")
        oracle_r = self.run_harbor_pass(task_dir, "oracle", work_logs / "oracle")
        outcome.nop_reward = nop_r
        outcome.oracle_reward = oracle_r
        outcome.matrix_passed = nop_r == 0.0 and oracle_r == 1.0

        if run_mutation:
            caught, details = self.run_mutation_test(task_dir, work_logs)
            outcome.mutation_caught = caught
            outcome.mutation_details = details

        return outcome
