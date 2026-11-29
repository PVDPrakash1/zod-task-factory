#!/usr/bin/env python3
"""Stamp the exact 40-char git commit hash from a local colinhacks/zod clone into sample tasks."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: pin_base_commit.py <path-to-colinhacks-zod>", file=sys.stderr)
        return 2

    repo = Path(sys.argv[1]).resolve()
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError(f"Invalid SHA: {sha}")

    tasks_dir = Path(__file__).resolve().parent.parent / "samples" / "tasks"
    for task_dir in sorted(p for p in tasks_dir.iterdir() if p.is_dir()):
        toml_path = task_dir / "task.toml"
        toml_text = toml_path.read_text(encoding="utf-8")
        toml_text = re.sub(r'base_commit = "[0-9a-f]{40}"', f'base_commit = "{sha}"', toml_text)
        toml_path.write_text(toml_text, encoding="utf-8")

        dock_path = task_dir / "environment" / "Dockerfile"
        dock_text = dock_path.read_text(encoding="utf-8")
        dock_text = re.sub(r"git checkout [0-9a-f]{40}", f"git checkout {sha}", dock_text)
        dock_path.write_text(dock_text, encoding="utf-8")
        print(f"Pinned {task_dir.name} to {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
