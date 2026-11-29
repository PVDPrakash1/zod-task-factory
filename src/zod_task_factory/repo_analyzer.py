"""Repository analyzer for local colinhacks/zod clones."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RepoSnapshot:
    """Verified metadata and file inventory from a local colinhacks/zod checkout."""

    repo_path: Path
    base_commit: str
    is_clean: bool
    source_files: list[str]
    test_files: list[str]
    package_manager: str
    zod_version: str


class RepoAnalyzer:
    """Inspects a local colinhacks/zod repository at a clean starting commit."""

    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path.resolve()

    def _run_git(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def analyze(self, verify_clean: bool = True) -> RepoSnapshot:
        """Collect commit hash, cleanliness, source files, and existing vitest suites."""
        base_commit = self._run_git("rev-parse", "HEAD")
        if len(base_commit) != 40:
            raise ValueError(f"Expected 40-char commit hash, got: {base_commit!r}")

        status = self._run_git("status", "--porcelain")
        is_clean = status == ""
        if verify_clean and not is_clean:
            raise RuntimeError(
                "Repository working tree is dirty. Track 1 requires starting from a clean commit."
            )

        tracked = self._run_git("ls-files").splitlines()
        source_files = [
            f
            for f in tracked
            if f.endswith(".ts")
            and not f.endswith(".test.ts")
            and ("packages/zod/src/" in f or f.startswith("src/"))
        ]
        test_files = [f for f in tracked if f.endswith(".test.ts")]

        zod_version = "unknown"
        for pkg_rel in ("packages/zod/package.json", "package.json"):
            pkg_path = self.repo_path / pkg_rel
            if pkg_path.exists():
                data = json.loads(pkg_path.read_text(encoding="utf-8"))
                if data.get("name") == "zod" and "version" in data:
                    zod_version = str(data["version"])
                    break
                if zod_version == "unknown" and "version" in data:
                    zod_version = str(data["version"])

        return RepoSnapshot(
            repo_path=self.repo_path,
            base_commit=base_commit,
            is_clean=is_clean,
            source_files=sorted(source_files),
            test_files=sorted(test_files),
            package_manager="pnpm",
            zod_version=zod_version,
        )

    def verify_baseline_tests(self) -> tuple[bool, str]:
        """Run vitest on the unmodified repository to confirm all existing tests pass."""
        proc = subprocess.run(
            ["pnpm", "test"],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            timeout=300,
        )
        return proc.returncode == 0, proc.stdout + "\n" + proc.stderr
