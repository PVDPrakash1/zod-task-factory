"""Pydantic data models for generated Harbor 0.25.x task packages and validation."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


VariationAxis = Literal[
    "schema_primitive_or_format",
    "combinator_or_composition",
    "refinement_or_transform_pipeline",
    "error_formatting_or_introspection",
    "coercion_or_serialization",
]


class FeatureTaskSpec(BaseModel):
    """Structured specification for a single generated feature-development task."""

    task_id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9\-]{2,60}$")
    title: str
    variation_axis: VariationAxis
    target_modules: list[str] = Field(..., min_length=1)
    exported_symbols: list[str] = Field(..., min_length=1)
    behavioral_rules: list[str] = Field(..., min_length=2)
    instruction_md: str
    patch_diff: str
    feature_test_filename: str
    feature_test_code: str
    fail_to_pass: list[str] = Field(..., min_length=1)
    pass_to_pass: list[str] = Field(..., min_length=1)


class ValidationOutcome(BaseModel):
    """Result of validating a single Harbor task package."""

    task_id: str
    structural_ok: bool
    structural_errors: list[str] = Field(default_factory=list)
    nop_reward: float | None = None
    oracle_reward: float | None = None
    matrix_passed: bool = False
    mutation_caught: bool | None = None
    mutation_details: str = ""
