"""5-Axis Task Variation Strategy, Security Scope Filter, and Diversity Guard."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import FeatureTaskSpec, VariationAxis


VARIATION_AXES: tuple[VariationAxis, ...] = (
    "schema_primitive_or_format",
    "combinator_or_composition",
    "refinement_or_transform_pipeline",
    "error_formatting_or_introspection",
    "coercion_or_serialization",
)

AXIS_DESCRIPTIONS: dict[VariationAxis, str] = {
    "schema_primitive_or_format": (
        "Introduce a new primitive format check or standalone schema constructor with "
        "configurable validation parameters and typed ZodIssue diagnostics."
    ),
    "combinator_or_composition": (
        "Add or extend object, union, tuple, or record combinator rules affecting key "
        "handling, branch selection, or structural composition."
    ),
    "refinement_or_transform_pipeline": (
        "Extend parsing lifecycle hooks, side-effect taps, conditional refinements, or "
        "fallback recovery rules across sync and async execution paths."
    ),
    "error_formatting_or_introspection": (
        "Add new ZodError formatting projections, path normalization helpers, or schema "
        "introspection / JSON Schema export capabilities."
    ),
    "coercion_or_serialization": (
        "Introduce deterministic coercion rules, codec encode/decode extensions, or "
        "type-preserving serialization behaviours."
    ),
}

# Disallowed patterns per Administrative Rules & Security Scope
_DISALLOWED_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("external_network_call", re.compile(r"\b(fetch|axios|http\.request|https\.request|net\.connect)\s*\(")),
    ("dynamic_code_exec", re.compile(r"\b(eval|new Function|child_process|execSync|spawnSync)\b")),
    ("hardcoded_secret", re.compile(r"(AKIA[0-9A-Z]{16}|sk-[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z\-_]{35})")),
    ("bug_fix_framing", re.compile(r"\b(fix bug|regression fix|bugfix|hotfix|patch vulnerability)\b", re.I)),
)


@dataclass
class DiversityReport:
    """Result of checking semantic and structural uniqueness across 5 tasks."""

    passed: bool
    reasons: list[str]


def check_security_and_scope(spec: FeatureTaskSpec) -> list[str]:
    """Ensure task is a legitimate feature-development task within security scope."""
    violations: list[str] = []
    combined = "\n".join([spec.title, spec.instruction_md, spec.patch_diff, spec.feature_test_code])
    for label, pattern in _DISALLOWED_PATTERNS:
        if pattern.search(combined):
            violations.append(f"Scope/security violation ({label}) detected in task '{spec.task_id}'")
    # Prevent test leakage in instruction.md
    if "fail_to_pass" in spec.instruction_md or "pass_to_pass" in spec.instruction_md:
        violations.append(f"instruction.md in '{spec.task_id}' leaks verifier metadata")
    if spec.feature_test_filename in spec.instruction_md:
        violations.append(f"instruction.md in '{spec.task_id}' leaks test filename")
    return violations


def check_batch_diversity(specs: list[FeatureTaskSpec]) -> DiversityReport:
    """Verify that generated tasks cover distinct axes, symbols, and behavioral rules."""
    reasons: list[str] = []
    if len(specs) < 2:
        return DiversityReport(passed=True, reasons=[])

    axes = [s.variation_axis for s in specs]
    if len(set(axes)) < min(len(specs), len(VARIATION_AXES)):
        reasons.append(
            f"Insufficient variation axis coverage: got {len(set(axes))} unique axes for {len(specs)} tasks"
        )

    seen_symbols: dict[str, str] = {}
    for spec in specs:
        for sym in spec.exported_symbols:
            norm = sym.strip().lower()
            if norm in seen_symbols:
                reasons.append(
                    f"Duplicate exported symbol '{sym}' shared between '{seen_symbols[norm]}' and '{spec.task_id}'"
                )
            seen_symbols[norm] = spec.task_id

    # Pairwise Jaccard similarity on behavioral rule tokens to prevent simple rewording
    token_sets = [
        set(re.findall(r"[a-z0-9_]+", " ".join(s.behavioral_rules).lower()))
        for s in specs
    ]
    for i in range(len(specs)):
        for j in range(i + 1, len(specs)):
            union = token_sets[i] | token_sets[j]
            if not union:
                continue
            jaccard = len(token_sets[i] & token_sets[j]) / len(union)
            if jaccard > 0.60:
                reasons.append(
                    f"Tasks '{specs[i].task_id}' and '{specs[j].task_id}' have high behavioral overlap "
                    f"(Jaccard={jaccard:.2f} > 0.60)"
                )

    return DiversityReport(passed=len(reasons) == 0, reasons=reasons)
