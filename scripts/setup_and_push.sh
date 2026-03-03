#!/usr/bin/env bash
# Step 1: Initialize repo and push to GitHub.
# Set REPO_URL or use default below. Run from repo root.

set -e
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

REPO_URL="${REPO_URL:-https://github.com/swayanshurout-Mito/poc_ai_automation_errors.git}"

if [[ ! -d .git ]]; then
  echo "Initializing git..."
  [[ -f README.md ]] || echo "# poc_ai_automation_errors" >> README.md
  git init
  git add .
  git commit -m "first commit" || true
  git branch -M main
  git remote add origin "$REPO_URL"
  echo "Pushing to $REPO_URL ..."
  git push -u origin main
else
  echo "Git already initialized. Pushing latest to origin main..."
  git add -A
  git status
  git commit -m "chore: sync repo" || true
  git branch -M main
  git remote add origin "$REPO_URL" 2>/dev/null || true
  git remote set-url origin "$REPO_URL"
  git push -u origin main
fi

echo "Done: repo pushed to $REPO_URL"
