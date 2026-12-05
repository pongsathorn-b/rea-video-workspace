#!/usr/bin/env bash
# Commit daily/ (ledger, weights, report) from GitHub Actions and push, retrying if another job pushed first.
set -euo pipefail
msg="${1:-daily: update ledger}"
cd "$(dirname "$0")/../.."
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add daily/
git diff --cached --quiet && { echo "ledger unchanged"; exit 0; }
git commit -q -m "$msg [skip ci]"
for i in 1 2 3 4 5; do
  git push && exit 0
  echo "push rejected, rebasing (attempt $i)"; sleep $((i * 3))
  git pull --rebase -q
done
exit 1
