#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "Run inside the project Git repository."; exit 1; }
cd "$ROOT"
branch="$(git branch --show-current)"
[[ -n "$branch" ]] || { echo "Detached HEAD; checkout a branch first."; exit 1; }
[[ "$branch" != "main" ]] || { echo "Direct push to protected main is disabled."; exit 1; }
if [[ -n "$(git status --porcelain)" ]]; then
  git add -A
  if git diff --cached --name-only | grep -E '(^|/)(local\.properties|.*\.jks|.*\.keystore)$' >/dev/null; then
    echo "Local SDK/signing files staged; aborting."; exit 1
  fi
  if git diff --cached --no-ext-diff | grep -E '^[+].*(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY)' >/dev/null; then
    echo "Possible credential detected; aborting."; exit 1
  fi
  git diff --cached --quiet || git commit -m "${1:-chore: auto-sync local changes}"
fi
git fetch origin "$branch"
git pull --rebase --autostash origin "$branch"
git push origin "HEAD:$branch"
echo "Pushed safely to origin/$branch"
