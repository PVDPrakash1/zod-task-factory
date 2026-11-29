"""Automated Gemini-powered task factory pipeline for colinhacks/zod."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .config import FactoryConfig
from .gemini_client import GeminiClient
from .harbor_emitter import emit_harbor_task_package
from .models import FeatureTaskSpec, VariationAxis
from .repo_analyzer import RepoAnalyzer, RepoSnapshot
from .variation import (
    AXIS_DESCRIPTIONS,
    VARIATION_AXES,
    check_batch_diversity,
    check_security_and_scope,
)


SYSTEM_PROMPT = """You are a senior TypeScript library engineer building benchmark feature-development tasks for colinhacks/zod under the Harbor 0.25.x framework.
Rules:
1. Generate ONLY new feature-development tasks or extensions to existing behavior. Bug-fix tasks are strictly out of scope.
2. Every task starts from an unmodified repository at the given base_commit.
3. instruction.md is the ONLY file visible to the evaluated coding agent: be crystal clear about public API signatures, edge cases, TypeScript types, and error codes, while NEVER mentioning test filenames, fail_to_pass.json, or pass_to_pass.json.
4. patch_diff must be a valid unified git diff relative to the repository root.
5. feature_test_code must be a complete Vitest test suite importing from the repository and testing every requirement in fail_to_pass.
6. No external network calls, no dynamic code execution, and no hardcoded credentials.
Respond strictly in JSON matching the requested schema."""


class TaskFactoryGenerator:
    """Generates 5 substantively distinct Harbor 0.25.x task packages from colinhacks/zod."""

    def __init__(self, config: FactoryConfig, client: GeminiClient | None = None) -> None:
        self.config = config
        self.client = client

    def run(self, offline: bool = False, verify_clean: bool = True) -> list[Path]:
        """Analyze the repository, generate N diverse tasks, and emit Harbor packages."""
        self.config.validate_for_generation(offline=offline)
        analyzer = RepoAnalyzer(self.config.repo_path)
        snapshot = analyzer.analyze(verify_clean=verify_clean)

        specs: list[FeatureTaskSpec] = []
        axes = [VARIATION_AXES[i % len(VARIATION_AXES)] for i in range(self.config.task_count)]

        if offline:
            from .offline_catalog import build_offline_specs

            specs = build_offline_specs(snapshot, count=self.config.task_count)
        else:
            if self.client is None:
                self.client = GeminiClient(
                    api_key=self.config.gemini_api_key,
                    model=self.config.gemini_model,
                    timeout_sec=self.config.request_timeout_sec,
                )
            for idx, axis in enumerate(axes, start=1):
                spec = self._generate_single_with_repair(snapshot, axis, idx, specs)
                specs.append(spec)

        diversity = check_batch_diversity(specs)
        if not diversity.passed:
            raise RuntimeError(f"Task batch failed diversity check: {diversity.reasons}")

        emitted_dirs: list[Path] = []
        for spec in specs:
            violations = check_security_and_scope(spec)
            if violations:
                raise RuntimeError(f"Security/scope violation: {violations}")
            task_dir = emit_harbor_task_package(
                spec=spec,
                base_commit=snapshot.base_commit,
                out_root=self.config.output_dir,
                config=self.config,
            )
            emitted_dirs.append(task_dir)

        return emitted_dirs

    def _generate_single_with_repair(
        self,
        snapshot: RepoSnapshot,
        axis: VariationAxis,
        index: int,
        prior_specs: list[FeatureTaskSpec],
    ) -> FeatureTaskSpec:
        assert self.client is not None
        prior_summary = [
            {"task_id": s.task_id, "axis": s.variation_axis, "symbols": s.exported_symbols}
            for s in prior_specs
        ]
        sample_sources = "\n".join(snapshot.source_files[:40])
        sample_tests = "\n".join(snapshot.test_files[:25])

        user_prompt = (
            f"Repository: colinhacks/zod (version {snapshot.zod_version})\n"
            f"Base Commit: {snapshot.base_commit}\n"
            f"Task Index: {index} of {self.config.task_count}\n"
            f"Assigned Variation Axis: {axis} — {AXIS_DESCRIPTIONS[axis]}\n"
            f"Prior Tasks in Batch (must not overlap symbols or behavior): {prior_summary}\n\n"
            f"Available Source Files (subset):\n{sample_sources}\n\n"
            f"Available Regression Test Suites (subset):\n{sample_tests}\n\n"
            "Return a JSON object with keys: task_id, title, variation_axis, target_modules, "
            "exported_symbols, behavioral_rules, instruction_md, patch_diff, "
            "feature_test_filename, feature_test_code, fail_to_pass, pass_to_pass."
        )

        last_error = ""
        for attempt in range(self.config.max_repair_attempts + 1):
            prompt = user_prompt
            if last_error:
                prompt += f"\n\nPrevious attempt failed validation:\n{last_error}\nFix the issue."
            raw: dict[str, Any] = self.client.generate_json(SYSTEM_PROMPT, prompt)
            try:
                spec = FeatureTaskSpec.model_validate(raw) if hasattr(FeatureTaskSpec, 'model_validate') else FeatureTaskSpec.parse_obj(raw)
                violations = check_security_and_scope(spec)
                if violations:
                    last_error = "; ".join(violations)
                    continue
                patch_ok, patch_err = self._check_patch_applies(snapshot, spec.patch_diff)
                if not patch_ok:
                    last_error = f"git apply --check failed: {patch_err}"
                    continue
                return spec
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)

        raise RuntimeError(f"Failed to generate valid task for axis '{axis}': {last_error}")

    @staticmethod
    def _check_patch_applies(snapshot: RepoSnapshot, patch_diff: str) -> tuple[bool, str]:
        with tempfile.NamedTemporaryFile("w", suffix=".diff", delete=False, encoding="utf-8") as tmp:
            tmp.write(patch_diff.rstrip() + "\n")
            tmp_path = Path(tmp.name)
        try:
            proc = subprocess.run(
                ["git", "apply", "--check", str(tmp_path)],
                cwd=snapshot.repo_path,
                capture_output=True,
                text=True,
            )
            return proc.returncode == 0, proc.stderr.strip()
        finally:
            tmp_path.unlink(missing_ok=True)
