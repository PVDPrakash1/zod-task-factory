#!/usr/bin/env bash
set -euo pipefail

cd /app
git apply --check solution/patch.diff 2>/dev/null || git apply --check /solution/patch.diff
if [ -f solution/patch.diff ]; then
  git apply solution/patch.diff
else
  git apply /solution/patch.diff
fi

pnpm build
