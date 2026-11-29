#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app

# Copy feature test into the repository test tree without modifying committed files permanently
FEATURE_TEST_DEST="packages/zod/src/v4/classic/tests/object_require_at_least_one.test.ts"
mkdir -p "$(dirname "$FEATURE_TEST_DEST")"
cp "/tests/object_require_at_least_one.test.ts" "$FEATURE_TEST_DEST"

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
done < <(python3 -c 'import json; print("\n".join(json.load(open("/tests/pass_to_pass.json"))))')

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
    reward_path.write_text("0.0\n")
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
reward_path.write_text(f"{reward}\n")
PYEOF
