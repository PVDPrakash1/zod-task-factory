"""Harbor 0.25.x task package emitter for colinhacks/zod."""

from __future__ import annotations

import json
import stat
from pathlib import Path

from .config import FactoryConfig
from .models import FeatureTaskSpec


def _make_executable(path: Path) -> None:
    mode = path.stat().st_mode
    path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def emit_harbor_task_package(
    spec: FeatureTaskSpec,
    base_commit: str,
    out_root: Path,
    config: FactoryConfig,
) -> Path:
    """Write a complete Harbor 0.25.x task directory with all 5 required components."""
    task_dir = out_root / spec.task_id
    solution_dir = task_dir / "solution"
    tests_dir = task_dir / "tests"
    env_dir = task_dir / "environment"

    for d in (task_dir, solution_dir, tests_dir, env_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. instruction.md (sole file visible to evaluated AI coding system)
    (task_dir / "instruction.md").write_text(spec.instruction_md.strip() + "\n", encoding="utf-8")

    # 2. solution/patch.diff and solution/solve.sh
    patch_path = solution_dir / "patch.diff"
    patch_path.write_text(spec.patch_diff.rstrip() + "\n", encoding="utf-8")

    solve_sh = solution_dir / "solve.sh"
    solve_sh.write_text(
        """#!/usr/bin/env bash
set -euo pipefail

cd /app
git apply --check solution/patch.diff 2>/dev/null || git apply --check /solution/patch.diff
if [ -f solution/patch.diff ]; then
  git apply solution/patch.diff
else
  git apply /solution/patch.diff
fi

pnpm build
""",
        encoding="utf-8",
    )
    _make_executable(solve_sh)

    # 3. tests/ (feature test, fail_to_pass.json, pass_to_pass.json, test.sh)
    (tests_dir / spec.feature_test_filename).write_text(
        spec.feature_test_code.rstrip() + "\n", encoding="utf-8"
    )
    (tests_dir / "fail_to_pass.json").write_text(
        json.dumps(spec.fail_to_pass, indent=2) + "\n", encoding="utf-8"
    )
    (tests_dir / "pass_to_pass.json").write_text(
        json.dumps(spec.pass_to_pass, indent=2) + "\n", encoding="utf-8"
    )

    test_sh = tests_dir / "test.sh"
    test_sh.write_text(
        f"""#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app

# Copy feature test into the repository test tree without modifying committed files permanently
FEATURE_TEST_DEST="packages/zod/src/v4/classic/tests/{spec.feature_test_filename}"
mkdir -p "$(dirname "$FEATURE_TEST_DEST")"
cp "/tests/{spec.feature_test_filename}" "$FEATURE_TEST_DEST"

# Rebuild package if sources changed
pnpm build >/tmp/zod_build.log 2>&1 || true

# Run regression tests from pass_to_pass.json
REGRESSION_OK=1
while IFS= read -r reg_suite; do
  [ -z "$reg_suite" ] && continue
  if ! pnpm vitest run "$reg_suite" >/tmp/reg.log 2>&1; then
    REGRESSION_OK=0
    break
  fi
done < <(python3 -c 'import json; print("\\n".join(json.load(open("/tests/pass_to_pass.json"))))')

if [ "$REGRESSION_OK" -eq 0 ]; then
  echo "0.0" > /logs/verifier/reward.txt
  exit 0
fi

# Run new feature tests with JSON reporter to compute exact pass share
pnpm vitest run "$FEATURE_TEST_DEST" --reporter=json --outputFile=/tmp/feature_results.json >/tmp/feat.log 2>&1 || true

python3 - << 'PYEOF'
import json
from pathlib import Path

reward_path = Path("/logs/verifier/reward.txt")
res_path = Path("/tmp/feature_results.json")
f2p_path = Path("/tests/fail_to_pass.json")

expected = json.loads(f2p_path.read_text())
if not res_path.exists():
    reward_path.write_text("0.0\\n")
    raise SystemExit(0)

data = json.loads(res_path.read_text())
passed_titles = set()
for suite in data.get("testResults", []):
    for assertion in suite.get("assertionResults", []):
        if assertion.get("status") == "passed":
            passed_titles.add(assertion.get("title", ""))
            passed_titles.add(assertion.get("fullName", ""))

hits = sum(1 for case in expected if any(case in t for t in passed_titles))
reward = round(hits / len(expected), 4) if expected else 0.0
reward_path.write_text(f"{{reward}}\\n")
PYEOF
""",
        encoding="utf-8",
    )
    _make_executable(test_sh)

    # 4. environment/Dockerfile
    dockerfile = env_dir / "Dockerfile"
    dockerfile.write_text(
        f"""FROM {config.docker_base_image}

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \\
    git ca-certificates python3 curl \\
    && rm -rf /var/lib/apt/lists/*

RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /app
RUN git clone https://github.com/colinhacks/zod.git /app \\
    && git checkout {base_commit}

RUN pnpm install --frozen-lockfile && pnpm build
""",
        encoding="utf-8",
    )

    # 5. task.toml
    escaped_title = spec.title.replace('"', '\\"')
    task_toml = task_dir / "task.toml"
    task_toml.write_text(
        f"""version = "1.0"

[metadata]
repository = "colinhacks/zod"
base_commit = "{base_commit}"
license = "MIT"
category = "feature-development"
variation_axis = "{spec.variation_axis}"
harbor_version = "{config.harbor_version}"
task_id = "{spec.task_id}"
title = "{escaped_title}"

[verifier]
timeout_sec = {config.verifier_timeout_sec}.0

[agent]
timeout_sec = {config.agent_timeout_sec}.0

[environment]
build_timeout_sec = 600.0
cpus = 2
memory_mb = 4096
storage_mb = 8192
""",
        encoding="utf-8",
    )

    return task_dir
