"""Configuration management for the Zod Coding Task Factory."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FactoryConfig:
    """Runtime configuration loaded from environment variables and CLI flags."""

    repo_path: Path
    output_dir: Path
    gemini_api_key: str = field(default_factory=lambda: os.environ.get("GEMINI_API_KEY", ""))
    gemini_model: str = field(
        default_factory=lambda: os.environ.get("GEMINI_MODEL", "gemini-2.5-pro")
    )
    harbor_version: str = "0.25.0"
    task_count: int = 5
    max_repair_attempts: int = 2
    request_timeout_sec: int = 120
    docker_base_image: str = "node:22-bookworm-slim"
    agent_timeout_sec: int = 600
    verifier_timeout_sec: int = 300

    def validate_for_generation(self, offline: bool = False) -> None:
        if not self.repo_path.exists():
            raise FileNotFoundError(f"Repository path does not exist: {self.repo_path}")
        if not offline and not self.gemini_api_key:
            raise EnvironmentError(
                "GEMINI_API_KEY environment variable is required for live generation. "
                "Export GEMINI_API_KEY or pass --offline for deterministic template mode."
            )
