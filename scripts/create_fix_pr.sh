#!/usr/bin/env bash
# Create a branch with SAST fixes, push, and open a PR.
# Requires: gh (GitHub CLI) installed and authenticated.

set -e
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

BRANCH="${SAST_FIX_BRANCH:-fix/sast-auto-fixes}"
PR_TITLE="${SAST_PR_TITLE:-Fix SAST findings (auto-generated)}"
PR_BODY="${SAST_PR_BODY:-Automated fixes for Semgrep SAST findings. Please review before merging.}"

if [[ -z "$(git status --porcelain)" ]]; then
  echo "No changes to commit. Skip creating PR."
  exit 0
fi

git checkout -b "$BRANCH" 2>/dev/null || git checkout "$BRANCH"
git add -A
git commit -m "fix: apply SAST auto-fixes from Semgrep + LLM"
git push -u origin "$BRANCH"

if command -v gh &>/dev/null; then
  gh pr create --title "$PR_TITLE" --body "$PR_BODY" --base main --head "$BRANCH"
  echo "PR created."
else
  echo "Install GitHub CLI (gh) and run: gh pr create --title \"$PR_TITLE\" --body \"$PR_BODY\" --base main --head $BRANCH"
fi
