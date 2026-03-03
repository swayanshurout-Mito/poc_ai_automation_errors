#!/usr/bin/env bash
# Full automation: push repo → run SAST → auto-fix with LLM → create PR with fixes.
#
# Prerequisites:
#   - python3, pip (python3 -m pip install semgrep anthropic openai)
#   - ANTHROPIC_API_KEY or OPENAI_API_KEY set
#   - gh (GitHub CLI) installed and logged in (for PR creation)
#   - Git remote: https://github.com/swayanshurout-Mito/poc_ai_automation_errors.git
#
# Usage:
#   REPO_URL=https://github.com/you/repo.git ./scripts/full_automation.sh
#   Or run as-is to use default repo.

set -e
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

echo "=== 1. Push to GitHub ==="
"$REPO_ROOT/scripts/setup_and_push.sh"

echo ""
echo "=== 2. Run SAST (Semgrep) ==="
"$REPO_ROOT/scripts/run_semgrep.sh"

echo ""
echo "=== 3. Auto-fix findings with LLM ==="
python3 "$REPO_ROOT/scripts/run_sast_and_autofix.py"

echo ""
echo "=== 4. Create PR with fixes ==="
"$REPO_ROOT/scripts/create_fix_pr.sh"

echo ""
echo "=== Done ==="
