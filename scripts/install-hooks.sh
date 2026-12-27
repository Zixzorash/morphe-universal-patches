#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "Run inside a cloned repository."; exit 1; }
HOOK="$ROOT/.git/hooks/post-commit"
mkdir -p "$(dirname "$HOOK")"
cat > "$HOOK" <<'HOOK_EOF'
#!/usr/bin/env bash
set -e
branch="$(git branch --show-current)"
if [[ -z "$branch" || "$branch" == "main" ]]; then
  echo "[auto-push] Skipping detached HEAD or protected main."
  exit 0
fi
if git show --format= --no-ext-diff HEAD | grep -E '(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY)' >/dev/null; then
  echo "[auto-push] Possible credential detected in latest commit; push blocked."
  exit 0
fi
git push origin "HEAD:$branch" || echo "[auto-push] Push failed; local commit remains safe."
HOOK_EOF
chmod +x "$HOOK"
echo "Installed post-commit auto-push hook (non-main branches only; basic secret scan enabled)."
